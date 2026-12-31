"""Scoring regression tests independent of the game installation."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.ygoenv.adapter import Adapter
from game_first_exam.benchmarks.ygoenv.metric_rules import validate_metrics


class Scoring(unittest.TestCase):
    def test_series_thresholds(self):
        for total, required, wins, score, last_seat in (
            (5, 3, 2, 0, 0), (5, 3, 3, 100, 1), (3, 3, 2, 0, 1), (3, 3, 3, 100, 0),
        ):
            with self.subTest(total=total, wins=wins):
                maximum = total * 2000
                instance = dict(duels_total=total, duels_required=required,
                                native_max_steps=maximum, play_mode='self')
                metrics = dict(success=int(bool(score)), completion_score=score,
                               native_return=0.5, native_steps=300, native_max_steps=maximum,
                               native_done=True, duels_total=total, duels_played=total,
                               duels_required=required, duels_won=wins, winner=last_seat,
                               final_reward=0.5, win_reason=1)
                final = dict(metrics=metrics, success=bool(score), steps=300, terminated=True,
                             truncated=False, reason='native_terminated', **{'return': 0.5})
                validate_metrics(final, instance)
                final['success'] = not final['success']
                metrics.update(success=int(final['success']), completion_score=100-score)
                with self.assertRaises(ValueError):
                    validate_metrics(final, instance)

    def test_final_duel_must_agree_with_series(self):
        instance = dict(duels_total=3, duels_required=3, native_max_steps=6000, play_mode='self')
        metrics = dict(success=1, completion_score=100, native_return=-1.0, native_steps=60,
                       native_max_steps=6000, native_done=True, duels_total=3, duels_played=3,
                       duels_required=3, duels_won=3, winner=0, final_reward=-1.0)
        final = dict(metrics=metrics, success=True, steps=60, terminated=True,
                     truncated=False, **{'return': -1.0})
        validate_metrics(final, instance)
        metrics['winner'] = 1
        with self.assertRaises(ValueError):
            validate_metrics(final, instance)

    def test_opponent_truncation_is_not_a_win(self):
        a = Adapter.__new__(Adapter)
        a.ended = a.duel_native_done = False
        a.duel_reward = a.total_reward = 0.0
        a.steps = a.duel_steps = a.duel_index = 0
        a.phase_max_steps = a.duels_total = a.duels_required = 1
        a.duel_results, a._recent = [], []
        a.duel_win_reason = a.duel_final_reward = a.duel_winner = None
        a.play_mode = 'self'
        a.info = {'num_options': 1, 'to_play': 0}
        a._option_labels = lambda: {}
        a._model_action = lambda: 0
        transitions = iter([({}, 0.0, False, False, {'num_options': 1, 'to_play': 1}),
                            ({}, 0.0, False, True, {'to_play': 1})])
        a.env = SimpleNamespace(step=lambda action: next(transitions))
        step = a.step('0')
        self.assertFalse(step.terminated)
        self.assertTrue(step.truncated)
        self.assertIsNone(a.winner)
        self.assertFalse(a.success())

    def test_opponent_ends_duel(self):
        a = Adapter.__new__(Adapter)
        a.ended = a.duel_native_done = False
        a.duel_reward = a.total_reward = 0.0
        a.steps = a.duel_steps = a.duel_index = 0
        a.phase_max_steps = a.duels_total = a.duels_required = 1
        a.duel_results, a._recent = [], []
        a.duel_win_reason = None
        a.play_mode = 'self'
        a.info = {'num_options': 1, 'to_play': 0}
        a._option_labels = lambda: {}
        a._model_action = lambda: 0
        transitions = iter([({}, 0.0, False, False, {'num_options': 1, 'to_play': 1}),
                            ({}, 0.75, True, False, {})])
        a.env = SimpleNamespace(step=lambda action: next(transitions))
        step = a.step('0')
        self.assertEqual(step.reward, 0.75)
        self.assertEqual(a.total_reward, step.reward)
        self.assertTrue(step.terminated)
        self.assertFalse(a.success())


if __name__ == '__main__':
    unittest.main()
