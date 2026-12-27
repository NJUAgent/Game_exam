"""Scoring regression tests independent of the game installation."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.vgc.adapter import Adapter, initial_fingerprint
from game_first_exam.benchmarks.vgc.metric_rules import validate_metrics
from game_first_exam.benchmarks.vgc.instance_schema import validate


class Scoring(unittest.TestCase):
    def test_frozen_matchups(self):
        tasks = sorted((ROOT / 'game_first_exam/tasks/vgc').glob('*/tests/instance.json'))
        self.assertEqual(len(tasks), 18)
        for path in tasks:
            with self.subTest(task=path.parents[1].name):
                instance = json.loads(path.read_bytes())
                sim = path.parents[1] / 'environment/sim/instance.json'
                validate(instance)
                for field, value in [('family', 'vs-unknown'), ('num_heldout_teams', 0)]:
                    with self.assertRaises(ValueError):
                        validate({**instance, field: value})
                self.assertEqual(instance, json.loads(sim.read_bytes()))
                self.assertEqual(initial_fingerprint(instance), instance['initial_state_sha256'])

    def test_series(self):
        a = Adapter.__new__(Adapter)
        a._games_per_episode = 5
        a.steps = 10
        a.return_ = 0.0
        a._write_replay_log = lambda: None
        for a._completed, a._wins in [(0, 0), (3, 2), (3, 3), (5, 2), (5, 3), (5, 5)]:
            with self.subTest(played=a._completed, wins=a._wins):
                a._results = [dict(end_step=2 * (i + 1), truncated=False,
                                   outcome='win' if i < a._wins else 'loss')
                              for i in range(a._completed)]
                final = dict(success=a.success(), terminated=a._completed == 5,
                             metrics=a.metrics(), truncated=False, steps=20 if a._completed == 5 else 21, **{'return': 0.0})
                self.assertEqual(a.success(), a._wins >= 3)
                self.assertEqual(final['metrics']['games_played'], a._completed)
                self.assertEqual(final['metrics']['completion_score'], 20 * a._wins)
                validate_metrics(final, {'games_per_episode': 5})
                final['metrics']['wins'] += 1
                with self.assertRaises(ValueError):
                    validate_metrics(final, {'games_per_episode': 5})

    def test_native_draw_and_incomplete_joint_order(self):
        final = dict(success=False, terminated=False, truncated=True, steps=2,
                     metrics=dict(native_steps=1, native_return=0.0, wins=0, games_played=1,
                                  win=0, completion_score=0,
                                  battle_results=[dict(end_step=1, outcome='draw', truncated=True)]))
        final['return'] = 0.0
        validate_metrics(final, {'games_per_episode': 1})
        final['steps'] = 3
        with self.assertRaises(ValueError):
            validate_metrics(final, {'games_per_episode': 1})

    def test_switch_conflict_is_atomic(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        def order(actions, battle, strict):
            self.assertTrue(strict)
            if actions[0] == actions[1]:
                raise ValueError('duplicate switch')

        a = Adapter.__new__(Adapter)
        a._DoublesEnv = SimpleNamespace(get_action_mask_individual=lambda b, i: [0, 1, 1],
                                         action_to_order=order)
        a.env = SimpleNamespace(env=SimpleNamespace(agent1_to_move=True), step=Mock())
        a.battle, a._pending, a._slot, a.steps, a.ended = object(), [], 0, 0, False
        a.step('1')
        self.assertEqual(a._legal_actions(), [2])
        self.assertFalse(a.is_legal_action('1'))
        self.assertTrue(a.is_legal_action('2'))
        with self.assertRaises(ValueError):
            a.step('1')
        # Even a stale listing cannot override the check before submission.
        a._legal_actions = lambda: [1, 2]
        with self.assertRaises(ValueError):
            a.step('1')
        self.assertEqual((a._pending, a._slot, a.steps), ([1], 1, 0))
        a.env.step.assert_not_called()

    def test_single_battle(self):
        final = dict(success=True, terminated=True, truncated=False, steps=2, **{'return': 0.0},
                     metrics=dict(native_steps=1, native_return=0.0, wins=1, games_played=1,
                                  win=1, completion_score=100,
                                  battle_results=[dict(end_step=1, outcome='win', truncated=False)]))
        validate_metrics(final, {'games_per_episode': 1})
        row = final['metrics']['battle_results'][0]
        for key, value in [('outcome', 'loss'), ('end_step', 2), ('truncated', True)]:
            original = row[key]
            row[key] = value
            with self.assertRaises(ValueError):
                validate_metrics(final, {'games_per_episode': 1})
            row[key] = original
        final['metrics']['completion_score'] = 80
        with self.assertRaises(ValueError):
            validate_metrics(final, {'games_per_episode': 1})


if __name__ == '__main__':
    unittest.main()
