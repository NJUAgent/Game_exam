"""Scoring regression tests independent of the game installation."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.sapai.metric_rules import validate_metrics


class Scoring(unittest.TestCase):
    def test_third_loss_is_a_policy_stop(self):
        instance = dict(runs=1, runs_required=1, max_losses=2, target_wins=10,
                        native_max_steps=1000)
        metrics = dict(success=0, completion_score=0, native_return=0, native_steps=37,
                       native_max_steps=1000, native_done=False, runs_total=1, runs_played=1,
                       runs_required_success=1, runs_won=0, wins=2, losses=3, lives=2,
                       turn=8, target_wins=10, max_losses=2)
        final = dict(metrics=metrics, success=False, steps=37, terminated=False,
                     truncated=False, reason='policy_stop', **{'return': 0})
        validate_metrics(final, instance)
        metrics['losses'] = 2
        with self.assertRaises(ValueError):
            validate_metrics(final, instance)

    def test_failed_last_run(self):
        instance = dict(runs=5, runs_required=4, max_losses=None, target_wins=10,
                        native_max_steps=5000)
        metrics = dict(success=1, completion_score=100, native_return=0, native_steps=200,
                       native_max_steps=5000, native_done=True, runs_total=5, runs_played=5,
                       runs_required_success=4, runs_won=4, wins=6, losses=5, lives=0,
                       turn=12, target_wins=10, max_losses=None)
        final = dict(metrics=metrics, success=True, steps=200, terminated=True,
                     truncated=False, **{'return': 0})
        validate_metrics(final, instance)
        metrics['runs_won'] = 5
        with self.assertRaises(ValueError):
            validate_metrics(final, instance)


if __name__ == '__main__':
    unittest.main()
