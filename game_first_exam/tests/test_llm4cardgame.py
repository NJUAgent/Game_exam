"""Public RLCard subset: native equivalence and player observation boundaries.

No Docker/model calls. Shared dynamic-action validation is deliberately not
implemented here; see the benchmark README's integration blockers.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import rlcard

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'game_first_exam/runtime'), str(ROOT / 'scripts')]
from game_schemas import register_schemas
from config_schema import validate_instance
from encoding import state_hash
from grade import grade
from server import Game

register_schemas()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


adapter_module = module('card_adapter', ROOT / 'game_first_exam/benchmarks/llm4cardgame/adapter.py')
rules = module('card_metrics', ROOT / 'game_first_exam/benchmarks/llm4cardgame/metric_rules.py')
TASKS = sorted((ROOT / 'game_first_exam/tasks/llm4cardgame').glob('*-standard'))


class CardAdapters(unittest.TestCase):
    def config(self, task):
        return json.loads((task / 'tests/instance.json').read_text())

    def test_exactly_one_reset_read_only_and_references(self):
        self.assertEqual(len(TASKS), 10)
        for task in TASKS:
            instance = self.config(task)
            validate_instance(instance)
            with self.subTest(task=task.name):
                original = rlcard.make
                reset_calls = []
                def make(*args, **kwargs):
                    env = original(*args, **kwargs)
                    reset = env.reset
                    def counted():
                        reset_calls.append(1)
                        if len(reset_calls) > 1:
                            raise AssertionError('second reset')
                        return reset()
                    env.reset = counted
                    return env
                with patch.object(adapter_module.rlcard, 'make', make):
                    a = adapter_module.Adapter(instance)
                self.addCleanup(a.close)
                self.assertEqual(len(reset_calls), 1)
                self.assertFalse(a.env.allow_step_back)
                self.assertEqual(a.fingerprint(), instance['initial_state_sha256'])
                native_env = a.env
                for action in json.loads((task / 'solution/actions.json').read_text()):
                    before = a.fingerprint()
                    a.spec(); a.observe(); a.frame(); a.metrics(); a.validate_action(action)
                    self.assertEqual(a.fingerprint(), before)
                    transition = a.step(action)
                    self.assertFalse(transition.truncated)
                    self.assertIs(a.env, native_env)
                    self.assertEqual(transition.terminated, a.env.is_over())
                self.assertTrue(a.success())
                self.assertEqual(a.total_return, float(a.env.get_payoffs()[a.seat]))
                before = a.fingerprint()
                with self.assertRaises(ValueError):
                    a.step(action)
                self.assertEqual(a.fingerprint(), before)

    def test_current_legality_check_does_not_mutate_or_use_native_fallback(self):
        for task in TASKS:
            a = adapter_module.Adapter(self.config(task))
            self.addCleanup(a.close)
            before = a.fingerprint()
            illegal = [v for v in a.spec()['action_schema']['enum'] if v not in a.observe()['legal_actions']]
            for action in illegal[:1] + ['reset', 'get_perfect_information', 'step_back']:
                with self.assertRaises(ValueError):
                    a.validate_action(action)
                with self.assertRaises(ValueError):
                    a.step(action)
                self.assertEqual(a.fingerprint(), before)

    def test_native_rollout_equivalence_across_games_and_seats(self):
        # Independently replay both sides through the upstream engine. This checks
        # the adapter's turn compression, RNG consumption and payoff mapping.
        for task in TASKS:
            instance = self.config(task)
            a = adapter_module.Adapter(instance)
            self.addCleanup(a.close)
            native = rlcard.make(instance['env_id'], config={'seed': instance['seed'], 'allow_step_back': False})
            state, player = native.reset()
            rng = np.random.RandomState(instance['opponent_seed'])
            sequence = iter(json.loads((task / 'solution/actions.json').read_text()))
            for _ in range(8192):
                if native.is_over(): break
                if player == a.seat:
                    self.assertEqual(a.player, player)
                    self.assertEqual(state_hash(adapter_module.audit_value(native.game)),
                                     state_hash(adapter_module.audit_value(a.env.game)))
                    action = next(sequence)
                    index = a._legal()[action]
                    a.step(action)
                else:
                    legal = list(state['legal_actions'])
                    index = int(legal[rng.randint(len(legal))])
                state, player = native.step(index)
            self.assertTrue(native.is_over())
            self.assertEqual(native.timestep, a.env.timestep)
            self.assertEqual(list(native.get_payoffs()), a.payoffs)
            self.assertEqual(state_hash(adapter_module.audit_value(native.game)),
                             state_hash(adapter_module.audit_value(a.env.game)))

    def test_unseen_hand_and_deck_do_not_affect_player_observation(self):
        task = next(t for t in TASKS if 'leduc-holdem-i01' in t.name)
        a = adapter_module.Adapter(self.config(task))
        self.addCleanup(a.close)
        visible = a.observe(); before = a.fingerprint()
        opponent = a.env.game.players[1-a.seat]
        opponent.hand, a.env.game.dealer.deck[0] = a.env.game.dealer.deck[0], opponent.hand
        a.state = a.env.get_state(a.seat)
        self.assertNotEqual(a.fingerprint(), before)
        self.assertEqual(a.observe(), visible)
        self.assertNotIn('hand_cards', json.dumps(visible))
        self.assertEqual(set(visible), {'player_id', 'state', 'legal_actions', 'action_history', 'terminal_payoff'})

    def test_terminal_snapshot_never_switches_to_opponent_view(self):
        for task in TASKS:
            a = adapter_module.Adapter(self.config(task))
            self.addCleanup(a.close)
            for action in json.loads((task / 'solution/actions.json').read_text()):
                last_safe = a.observe()
                a.step(action)
            self.assertTrue(a.ended)
            # Any attempt to fetch a fresh native terminal observation is a bug.
            with patch.object(a.env, 'get_state', side_effect=AssertionError('terminal state leak')):
                terminal = a.observe()
                a.frame()
            self.assertEqual(terminal['state'], last_safe['state'])
            self.assertEqual(terminal['legal_actions'], [])
            self.assertEqual(terminal['terminal_payoff'], a.total_return)
            self.assertEqual(terminal['player_id'], a.seat)

    def test_metric_consistency_and_unfinished_hand(self):
        for task in TASKS:
            instance = self.config(task)
            a = adapter_module.Adapter(instance)
            self.addCleanup(a.close)
            def final():
                return {'metrics': a.metrics(), 'steps': a.decisions, 'return': a.total_return,
                        'success': a.success(), 'terminated': a.ended, 'truncated': False}
            rules.validate_metrics(final(), instance)
            for action in json.loads((task / 'solution/actions.json').read_text()):
                a.step(action)
            f = final(); rules.validate_metrics(f, instance)
            for key in ('win_score', 'native_return', 'controlled_decisions', 'native_over'):
                bad = copy.deepcopy(f)
                bad['metrics'][key] = 99
                with self.assertRaises(ValueError):
                    rules.validate_metrics(bad, instance)
            self.assertTrue(a.success())

    def test_configuration_rejects_unknown_native_settings(self):
        instance = self.config(TASKS[0])
        for change in ({'opponent':'omniscient'}, {'controlled_player': True}, {'opponent_seed': -1},
                       {'env_id':'mahjong'}, {'allow_step_back':True}, {'max_steps':True}):
            with self.subTest(change=change), self.assertRaises((ValueError, TypeError)):
                validate_instance({**instance, **change})

    def test_legal_action_service_smoke_and_trusted_grading(self):
        # This validates the existing legal-action path only. It does not claim
        # current-state illegal actions are handled by the shared service.
        for task in TASKS:
            instance = self.config(task)
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as out:
                game = Game(adapter_module.Adapter(instance), instance, out)
                try:
                    self.assertIsNone(game.final)
                    for action in json.loads((task / 'solution/actions.json').read_text()):
                        game.submit({'action': action, 'expected_step': game.steps,
                                     'request_id': str(game.steps)})
                    result = grade(game.final, instance, rules.validate_metrics)
                    self.assertEqual(result['success'], 1)
                    self.assertEqual(result['infra_error'], 0)
                    record = json.loads((Path(out) / 'recording.json').read_text())
                    self.assertIsNone(record['render_error'])
                    self.assertGreater((Path(out) / 'replay.mp4').stat().st_size, 1000)
                    tampered = copy.deepcopy(game.final)
                    tampered['metrics']['win_score'] = 0
                    with self.assertRaises(ValueError):
                        grade(tampered, instance, rules.validate_metrics)
                finally:
                    game.close()


if __name__ == '__main__':
    unittest.main()
