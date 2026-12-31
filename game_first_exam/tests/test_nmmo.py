"""Real Neural MMO 2.0 equivalence, observation boundary and sealed grading tests."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import nmmo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from config_schema import register_instance_schema, validate_instance
from encoding import state_hash
from grade import grade
from server import Game, InvalidAction


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'game_first_exam/benchmarks/nmmo' / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


adapter = module('nmmo_adapter', 'adapter.py')
schema = module('nmmo_schema', 'instance_schema.py')
rules = module('nmmo_metrics', 'metric_rules.py')
register_instance_schema(schema)
TASKS = sorted((ROOT / 'game_first_exam/tasks/nmmo').glob('*-i0[12]-standard'))


def instance(task=TASKS[0]):
    return json.loads((task / 'tests/instance.json').read_text())


class NeuralMMOTests(unittest.TestCase):
    def test_bundled_source_is_hash_checked_without_network(self):
        installer = module('nmmo_installer', 'install_native.py')
        source = json.loads((ROOT / 'game_first_exam/benchmarks/nmmo/SOURCE.json').read_text())
        with patch.object(installer.urllib.request, 'urlopen', side_effect=AssertionError('unexpected network')):
            self.assertEqual(len(installer.download(source)), 703175)
            with self.assertRaises(ValueError):
                installer.download({**source, 'sha256': '0'*64})

    def test_native_equivalence_one_reset_and_read_only(self):
        self.assertEqual(len(TASKS), 4)
        for task in TASKS:
            config = instance(task)
            validate_instance(config)
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as directory:
                resets = []
                original = nmmo.Env.reset
                def counted(env, *args, **kwargs):
                    resets.append(1)
                    return original(env, *args, **kwargs)
                with patch.object(nmmo.Env, 'reset', counted):
                    a = adapter.Adapter(config)
                try:
                    self.assertEqual(resets, [1])
                    self.assertEqual(a.fingerprint(), config['initial_state_sha256'])
                    native = nmmo.Env(adapter.make_config(directory), seed=config['seed'])
                    try:
                        observations = native.reset(map_id=1, make_task_fn=lambda: adapter.tasks(config, native.possible_agents))
                        self.assertEqual(state_hash(a.observe()['native']), state_hash(adapter.public(observations[1])))
                        for action in json.loads((task / 'solution/actions.json').read_text()):
                            before = a.fingerprint()
                            a.spec(); a.observe(); a.frame(); a.metrics(); a.success(); a.validate_action(action)
                            self.assertEqual(a.fingerprint(), before)
                            observations, rewards, dones, _ = native.step({1: json.loads(action)})
                            transition = a.step(action)
                            self.assertEqual(transition.reward, float(rewards[1]))
                            self.assertEqual(transition.terminated, dones[1])
                            self.assertFalse(transition.truncated)
                            self.assertEqual(state_hash(a.observe()['native']), state_hash(adapter.public(observations[1])))
                            self.assertEqual(a.env._np_random.bit_generator.state, native._np_random.bit_generator.state)
                        self.assertTrue(a.ended)
                        self.assertFalse(a.observe()['alive'])
                        self.assertEqual(state_hash(a.observe()['native']), state_hash(adapter.public(native.obs[1].to_gym())))
                    finally:
                        native.close()
                finally:
                    a.close()

    def test_reject_invalid_actions_without_mutation(self):
        a = adapter.Adapter(instance())
        try:
            before = a.fingerprint()
            for action in ('[]', '{bad}', '{"Move":{}}', '{"Reset":{}}', '{"Move":{"Direction":5}}',
                           '{"Move":{"Direction":true}}', '{"Move":{"Direction":0,"Direction":1}}',
                           '{"Attack":{"Style":0,"Target":-1}}'):
                with self.subTest(action=action), self.assertRaises(ValueError):
                    a.step(action)
                self.assertEqual(a.fingerprint(), before)
            # A syntactically valid absent target is handled by native ignore/no-op.
            a.step('{"Attack":{"Style":0,"Target":100}}')
            self.assertEqual(a.decisions, 1)
        finally:
            a.close()

    def test_service_grading_deduplication_and_failure_control(self):
        for task in TASKS:
            config = instance(task)
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as directory:
                a = adapter.Adapter(config)
                game = Game(a, config, Path(directory), wall_clock=1200)
                try:
                    self.assertIsNone(game.final)
                    with self.assertRaises(InvalidAction):
                        game.submit({'action': '{"Move":{}}', 'expected_step': 0, 'request_id': 'invalid'})
                    self.assertEqual(game.steps, 0)
                    for i, action in enumerate(json.loads((task / 'solution/actions.json').read_text())):
                        body = dict(action=action, expected_step=i, request_id=str(i))
                        response = game.submit(body)
                        self.assertEqual(response, game.submit(body))
                        self.assertEqual(game.steps, i+1)
                    result = grade(game.final, config, rules.validate_metrics)
                    self.assertTrue(result['result_valid'])
                    self.assertEqual(result['primary_score'], a.metrics()['task_score'])
                    corrupted = copy.deepcopy(game.final)
                    corrupted['metrics']['task_score'] = 1.0
                    with self.assertRaises(ValueError):
                        grade(corrupted, config, rules.validate_metrics)
                finally:
                    game.close()
        with tempfile.TemporaryDirectory() as directory:
            config = instance()
            game = Game(adapter.Adapter(config), config, Path(directory))
            try:
                game.finalize('agent_finished')
                self.assertEqual(grade(game.final, config, rules.validate_metrics)['primary_score'], 0)
                self.assertFalse(game.final['terminated'])
            finally:
                game.close()

    def test_world_and_cache_isolation(self):
        config = instance()
        original = copy.deepcopy(config)
        a, b = adapter.Adapter(config), adapter.Adapter(config)
        try:
            self.assertNotEqual(a.storage.name, b.storage.name)
            self.assertEqual(a.fingerprint(), b.fingerprint())
            before = b.fingerprint()
            a.step('{}')
            self.assertEqual(b.fingerprint(), before)
            self.assertEqual(config, original)
            self.assertEqual(a.config.PLAYER_N, 64)
            self.assertEqual(a.config.HORIZON, 128)
            self.assertEqual(a.env.scripted_agents, set(range(2, 65)))
            self.assertEqual(set(a.observe()), {'player_id', 'native', 'task', 'native_return', 'alive'})
        finally:
            a.close(); b.close()
        self.assertFalse(Path(a.storage.name).exists())
        self.assertFalse(Path(b.storage.name).exists())

    def test_native_horizon_mapping(self):
        # Test-only shortened native horizon: no change to any shipped configuration.
        # It tests the upstream single done API independently of death trajectories.
        original = adapter.make_config
        def short(path):
            config = original(path)
            config.set('HORIZON', 1)
            return config
        with patch.object(adapter, 'make_config', short):
            a = adapter.Adapter(instance(next(p for p in TASKS if 'survival-i01' in p.name)))
        try:
            transition = a.step('{}')
            self.assertTrue(transition.terminated)
            self.assertFalse(transition.truncated)
            self.assertTrue(a.observe()['alive'])
            self.assertTrue(a.native_done)
            self.assertTrue(a.success())
        finally:
            a.close()

    def test_fail_closed_profiles(self):
        config = instance()
        for changes in ({'extra': 1}, {'upstream_commit': 'unfixed'}, {'max_steps': 129},
                        {'target_distance': True}, {'opponent': 'random'},
                        {'metric_spec': {**config['metric_spec'], 'reducer': 'unknown'}},
                        {'engine_versions': {**config['engine_versions'], 'nmmo': '2.1.0'}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_instance({**config, **changes})


if __name__ == '__main__':
    unittest.main()
