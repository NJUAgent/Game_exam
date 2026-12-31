"""Synthetic HTTP contract safety checks; not native STS2 gameplay validation."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'game_first_exam/runtime'), str(ROOT / 'scripts')]

def module(name):
    path = ROOT / 'game_first_exam/benchmarks/agenticsts' / (name + '.py')
    spec = importlib.util.spec_from_file_location('sts_' + name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

sys.path.insert(0, str(ROOT / 'game_first_exam/benchmarks/agenticsts'))
adapter = module('adapter')
from game_schemas import load_schema
schema = load_schema('agenticsts')
from config_schema import validate_instance

class ContractSafety(unittest.TestCase):
    def test_fixture_and_unknown_configuration(self):
        value = json.loads((ROOT / 'game_first_exam/tests/benchmarks/agenticsts/instance.json').read_text())
        validate_instance(value)
        for changes in ({'unexpected': 1}, {'ascension': 1}, {'character': 'IRONCLAD'},
                        {'initialization': 'reset'}, {'upstream_commit': 'unknown'}, {'mod_version': '0.5.5-gameexam.2'}):
            with self.subTest(changes=changes), self.assertRaises((ValueError, TypeError)):
                validate_instance({**value, **changes})

    def test_native_endpoint_stays_loopback(self):
        for url in ('https://127.0.0.1:8128', 'http://example.com:8128',
                    'http://127.0.0.1:8128/debug', 'http://user:pass@localhost:8128'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                adapter.NativeClient(url)

    def test_ambiguous_action_json_rejected(self):
        for raw in ('{"action":"end_turn","action":"run_console_command"}',
                    '{"action":"end_turn","x":NaN}'):
            with self.assertRaises(ValueError):
                adapter._json(raw)

    def test_reset_console_and_parameter_injection_never_accepted(self):
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.closed = a.faulted = False
        a.state = {'available_actions': ['end_turn', 'run_console_command', 'embark'],
                   'game_over': None}
        for body in ({'action': 'run_console_command', 'command': 'win'},
                     {'action': 'embark'}, {'action': 'end_turn', 'command': 'win'},
                     {'action': 'end_turn', 'option_index': True}):
            with self.subTest(body=body), self.assertRaises(ValueError):
                a.validate_action(json.dumps(body))
        before = copy.deepcopy(a.state)
        a.validate_action('{"action":"end_turn"}')
        self.assertEqual(a.state, before)

class NativeTransitionSafety(unittest.TestCase):
    def test_enemy_animation_is_read_only_until_next_decision(self):
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.instance = {'native_run_id_sha256': adapter.run_identity('test-seed')}
        waiting = {'run_id': 'test-seed', 'available_actions': [], 'game_over': None}
        ready = {'run_id': 'test-seed', 'available_actions': ['end_turn'], 'game_over': None}
        class Reads:
            def __init__(self): self.routes = []
            def request(self, route):
                self.routes.append(route)
                return copy.deepcopy(ready)
        a.client = Reads()
        self.assertEqual(a._settle(waiting), ready)
        self.assertEqual(a.client.routes, ['/state', '/state'])

    def test_transition_rejects_another_native_run(self):
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.instance = {'native_run_id_sha256': adapter.run_identity('expected')}
        with self.assertRaisesRegex(RuntimeError, 'identity changed'):
            a._settle({'run_id': 'different', 'available_actions': ['end_turn']})

class PublicBoundary(unittest.TestCase):
    def test_draw_order_and_position_indices_are_not_public(self):
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.state = {'available_actions': ['end_turn'], 'game_over': None,
                   'combat': {'player': {'draw_cards': [{'index': 0, 'name': 'B'}, {'index': 1, 'name': 'A'}]}}}
        first = a.observe()['combat']['player']['draw_cards']
        a.state['combat']['player']['draw_cards'] = [{'index': 0, 'name': 'A'}, {'index': 1, 'name': 'B'}]
        self.assertEqual(first, a.observe()['combat']['player']['draw_cards'])
        self.assertTrue(all('index' not in card for card in first))

    def test_invalid_dynamic_action_does_not_consume_budget_or_fault(self):
        import tempfile
        from server import Game, InvalidAction
        class Engine:
            def spec(self): return adapter.Adapter.spec(self)
            def fingerprint(self): return '0' * 64
            def frame(self): return None
            def observe(self): return {}
            def validate_action(self, action): raise ValueError('not a legal target')
            def step(self, action): raise AssertionError('invalid action reached native game')
        value = json.loads((ROOT / 'game_first_exam/tests/benchmarks/agenticsts/instance.json').read_text())
        with tempfile.TemporaryDirectory() as output:
            game = Game(Engine(), value, output)
            self.assertIsNone(game.final)
            with self.assertRaises(InvalidAction):
                game.submit({'action': '{"action":"play_card","card_index":999}', 'expected_step': 0, 'request_id': 'invalid'})
            self.assertEqual(game.steps, 0)
            self.assertEqual(game.invalid_actions, 1)
            self.assertIsNone(game.final)

class AblationContract(unittest.TestCase):
    def test_five_conditions_have_distinct_supplied_context(self):
        import hashlib
        from sts_context import FrozenContext
        directory = ROOT / 'game_first_exam/benchmarks/agenticsts'
        names = ('skills-hand.json', 'skills-filled.json', 'memory-frozen.json')
        digests = {n: hashlib.sha256((directory / 'assets' / n).read_bytes()).hexdigest() for n in names}
        state = {'screen': 'MAP', 'act': 1}
        contexts = {c: FrozenContext(c, directory, {} if c in {'baseline-strict', 'prompt-only'} else digests).retrieve(state)
                    for c in ('baseline-strict', 'prompt-only', 'mode-a', 'mode-b-frozen', 'full-frozen')}
        self.assertIsNone(contexts['baseline-strict'])
        self.assertEqual(contexts['prompt-only']['skills'], [])
        self.assertTrue(contexts['mode-a']['skills'])
        self.assertTrue(contexts['mode-b-frozen']['skills'])
        self.assertNotEqual(contexts['mode-a']['skills'], contexts['mode-b-frozen']['skills'])
        self.assertEqual(contexts['mode-a']['skills'], contexts['full-frozen']['skills'])
        self.assertEqual(contexts['mode-a']['historical_episodes'], [])
        self.assertTrue(contexts['full-frozen']['historical_episodes'])
        self.assertLessEqual(len(contexts['full-frozen']['historical_episodes']), 2)

    def test_unknown_condition_and_corrupt_snapshot_are_rejected(self):
        from sts_context import FrozenContext
        with self.assertRaises(ValueError): FrozenContext('unknown', '.', {})
        directory = ROOT / 'game_first_exam/benchmarks/agenticsts'
        with self.assertRaisesRegex(ValueError, 'checksum'):
            FrozenContext('mode-a', directory, {n: '0' * 64 for n in ('skills-hand.json', 'skills-filled.json', 'memory-frozen.json')})

class ChestAnimationContract(unittest.TestCase):
    def test_open_chest_waits_past_repeated_early_snapshot(self):
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.instance = {'native_run_id_sha256': adapter.run_identity('seed')}
        early = {'run_id': 'seed', 'screen': 'CHEST', 'available_actions': ['choose_treasure_relic'], 'game_over': None}
        ready = {**early, 'available_actions': ['choose_treasure_relic', 'proceed']}
        class Reads:
            def __init__(self): self.states = [early, early, ready, ready]; self.calls = 0
            def request(self, route):
                self.calls += 1
                return copy.deepcopy(self.states.pop(0))
        a.client = Reads()
        self.assertEqual(a._settle(early, 'open_chest'), ready)
        self.assertEqual(a.client.calls, 4)

    def test_misnamed_claim_flag_is_not_given_to_the_agent(self):
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.state = {'available_actions': ['choose_treasure_relic'], 'game_over': None,
                   'chest': {'is_opened': True, 'has_relic_been_claimed': True, 'relic_options': [{'index': 0}]}}
        self.assertNotIn('has_relic_been_claimed', a.observe()['chest'])
        self.assertTrue(a.state['chest']['has_relic_been_claimed'])

    def test_drift_diagnostics_contain_paths_without_values(self):
        result = adapter._changed_paths({'run_id': 'private-seed-one'}, {'run_id': 'private-seed-two'})
        self.assertEqual(result, ['.run_id'])
        self.assertNotIn('private-seed', str(result))

class FinishedMinigameContract(unittest.TestCase):
    def test_finished_sphere_waits_for_native_proceed_button(self):
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.instance = {'native_run_id_sha256': adapter.run_identity('seed')}
        early = {'run_id': 'seed', 'screen': 'CRYSTAL_SPHERE', 'available_actions': ['crystal_sphere_set_tool'], 'game_over': None,
                 'crystal_sphere': {'is_finished': True, 'can_proceed': False, 'can_use_big_tool': True}}
        ready = {**early, 'available_actions': ['crystal_sphere_proceed'],
                 'crystal_sphere': {'is_finished': True, 'can_proceed': True, 'can_use_big_tool': False}}
        class Reads:
            def __init__(self): self.states = [early, early, ready, ready]; self.calls = 0
            def request(self, route): self.calls += 1; return copy.deepcopy(self.states.pop(0))
        a.client = Reads()
        self.assertEqual(a._settle(early, 'crystal_sphere_click_cell'), ready)
        self.assertEqual(a.client.calls, 4)



class SlowNativeTransition(unittest.TestCase):
    def test_animation_can_finish_after_old_30_second_guard(self):
        from unittest.mock import patch
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.instance = {'native_run_id_sha256': adapter.run_identity('slow')}
        waiting = {'run_id': 'slow', 'available_actions': [], 'game_over': None}
        ready = {**waiting, 'available_actions': ['end_turn']}
        clock = [0.0]
        class Reads:
            routes = []
            def request(self, route):
                self.routes.append(route)
                clock[0] += 20.0
                return copy.deepcopy(ready if clock[0] >= 40 else waiting)
        a.client = Reads()
        with patch.object(adapter.time, 'monotonic', side_effect=lambda: clock[0]), patch.object(adapter.time, 'sleep'):
            self.assertEqual(a._settle(waiting), ready)
        self.assertEqual(a.client.routes, ['/state'] * 3)

    def test_permanently_busy_engine_still_times_out_without_post(self):
        from unittest.mock import patch
        a = adapter.Adapter.__new__(adapter.Adapter)
        a.instance = {'native_run_id_sha256': adapter.run_identity('slow')}
        waiting = {'run_id': 'slow', 'available_actions': [], 'game_over': None}
        clock = [0.0]
        class Reads:
            def request(self, route):
                assert route == '/state'
                clock[0] += 30.0
                return copy.deepcopy(waiting)
        a.client = Reads()
        with patch.object(adapter.time, 'monotonic', side_effect=lambda: clock[0]), patch.object(adapter.time, 'sleep'):
            with self.assertRaisesRegex(RuntimeError, '120 seconds'):
                a._settle(waiting)

if __name__ == '__main__':
    unittest.main()
