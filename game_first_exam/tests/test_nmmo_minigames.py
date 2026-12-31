"""Native minigame equivalence, control boundaries, lifecycle and isolated grading."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

import nmmo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'game_first_exam/runtime'))
from config_schema import register_instance_schema, validate_instance, validate_spec
from encoding import state_hash
from server import Game
from grade import grade


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT/'game_first_exam/benchmarks/nmmo_minigames'/file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


adapter = module('mini_adapter', 'adapter.py')
schema = module('mini_schema', 'instance_schema.py')
rules = module('mini_metrics', 'metric_rules.py')
register_instance_schema(schema)
TASKS = sorted((ROOT/'game_first_exam/tasks/nmmo-minigames').glob('*-i0[12]-standard'))


def instance(task):
    return json.loads((task/'tests/instance.json').read_text())


class MinigameTests(unittest.TestCase):
    def test_fail_closed_profiles(self):
        self.assertEqual(len(TASKS), 10)
        for task in TASKS:
            value = instance(task)
            validate_instance(value)
            for key, replacement in [('world_profile', 'arbitrary'), ('control_profile', 'all-players'),
                                     ('opponent', 'arbitrary'), ('max_steps', 128), ('upstream_commit', '0'*40)]:
                bad = copy.deepcopy(value); bad[key] = replacement
                with self.assertRaises(ValueError): validate_instance(bad)

    def test_every_frozen_instance_matches_direct_native_engine(self):
        for task in TASKS:
            value = instance(task)
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as directory:
                a = adapter.Adapter(value)
                native = nmmo.Env(adapter.make_config(directory, value['family']), seed=value['seed'])
                try:
                    self.assertEqual(a.fingerprint(), value['initial_state_sha256'])
                    validate_spec(a.spec(), value)
                    # Gymnasium Discrete.n is a numpy scalar, unlike the older Gym API.
                    json.dumps(a.spec(), allow_nan=False)
                    json.dumps(a.observe(), allow_nan=False)
                    game = adapter.make_game(native, value['family'])
                    obs, _ = native.reset(map_id=1, game=game)
                    expected_roster = [1] if value['family']=='race-to-center' else list(range(1,9))
                    self.assertEqual(a.controlled, expected_roster)
                    self.assertEqual(a.env.scripted_agents, set(range(1,65))-set(expected_roster))
                    for _ in range(3):
                        before = a.fingerprint()
                        a.spec(); a.observe(); a.frame(); a.metrics(); a.success(); a.validate_action('{}')
                        self.assertEqual(before, a.fingerprint())
                        self.assertEqual(set(a.observe()['players']), {str(i) for i in expected_roster})
                        obs, rewards, _, _, _ = native.step({})
                        transition = a.step('{}')
                        self.assertAlmostEqual(transition.reward, sum(rewards.get(i,0) for i in expected_roster)/len(expected_roster))
                        for i in expected_roster:
                            self.assertEqual(state_hash(a.observe()['players'][str(i)]['native']), state_hash(adapter.public(obs[i])))
                        self.assertEqual(a.game.winners, game.winners)
                        self.assertEqual(a.env._np_random.bit_generator.state, native._np_random.bit_generator.state)
                        self.assertEqual(a.env._np_random._dir_idx, native._np_random._dir_idx)
                finally:
                    a.close(); native.close()

    def test_reject_cross_team_and_malformed_actions_without_advancing(self):
        a = adapter.Adapter(instance(TASKS[0]))
        try:
            before = a.fingerprint()
            for action in ('[]','{bad}','{"9":{}}','{"01":{}}','{"1":{"Reset":{}}}',
                           '{"1":{"Move":{"Direction":true}}}','{"1":{"Move":{"Direction":5}}}',
                           '{"1":{},"1":{}}','{"1":{"Move":{"Direction":1,"Direction":2}}}'):
                with self.subTest(action=action), self.assertRaises(ValueError): a.step(action)
                self.assertEqual(a.fingerprint(),before)
            a.step('{"1":{"Move":{"Direction":4}},"2":{}}')
            self.assertEqual(a.decisions,1)
        finally:a.close()

    def test_native_race_resurrection_is_not_controller_termination(self):
        task = next(t for t in TASKS if 'race-to-center-i01' in t.name)
        a = adapter.Adapter(instance(task))
        try:
            a.env.realm.players[1].health.update(0)
            transition = a.step('{}')
            self.assertIn(1,a.env.realm.players)
            self.assertTrue(a.env.realm.players[1].status.frozen)
            self.assertFalse(transition.terminated)
            self.assertFalse(a.ended)
        finally:a.close()

    def test_native_king_death_culls_whole_controlled_team(self):
        task = next(t for t in TASKS if 'protect-the-king-i01' in t.name)
        a = adapter.Adapter(instance(task))
        try:
            a.env.realm.players[1].health.update(0)
            transition=a.step('{}')
            self.assertEqual(a.observe()['alive_player_ids'],[])
            self.assertTrue(transition.terminated)
            self.assertFalse(a.success())
        finally:a.close()

    def test_native_team_victory_terminates_and_scores_one(self):
        task = next(t for t in TASKS if 'team-battle-i01' in t.name)
        a = adapter.Adapter(instance(task))
        try:
            # Test-only terminal scenario: native culling and winner rules still run.
            for i in range(9,65): a.env.realm.players[i].health.update(0)
            transition=a.step('{}')
            self.assertTrue(transition.terminated)
            self.assertTrue(a.game.is_over)
            self.assertEqual(a.game.winners,list(range(1,9)))
            self.assertEqual(a.metrics()['task_score'],1.0)
        finally:a.close()

    def test_full_waiting_episodes_grade_and_reject_forged_wins(self):
        for task in TASKS:
            if '-i02-' in task.name: continue
            value=instance(task)
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as directory:
                game=Game(adapter.Adapter(value),value,Path(directory),wall_clock=1200)
                try:
                    while game.final is None:
                        game.submit({'action':'{}','expected_step':game.steps,'request_id':str(game.steps)})
                    final=game.final
                    result=grade(final,value,rules.validate_metrics)
                    self.assertEqual(result['result_valid'],True)
                    self.assertEqual(final['metrics']['native_tick'],final['steps'])
                    forged=copy.deepcopy(final)
                    forged['metrics']['task_score']=0.5
                    with self.assertRaises(ValueError): grade(forged,value,rules.validate_metrics)
                finally:game.close()


if __name__=='__main__': unittest.main()
