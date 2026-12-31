"""Duel outcomes and series completion are distinct in FootsiesGym."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.footsies.metric_rules import validate_metrics


class Series(unittest.TestCase):
    instance = dict(opponents=['strong'] * 5, wins_required=4,
                    phase_max_steps=4000, native_max_steps=20000)

    def evidence(self, outcomes):
        rows = [dict(win=int(r > 0), terminated=int(r != 0), steps=20 if r else 4000,
                     p1=r, p2=-r) for r in outcomes]
        steps = sum(row['steps'] for row in rows)
        reward = sum(outcomes)
        complete = len(rows) == 5
        success = complete and outcomes.count(1) >= 4
        ended = complete and bool(outcomes[-1])
        m = dict(success=int(success), completion_score=100 * success, native_steps=steps,
                 native_max_steps=20000, native_return=reward, p1_reward=reward, p2_reward=-reward,
                 phases_total=5, phases_played=len(rows), phases_won=outcomes.count(1),
                 phases_terminated=sum(row['terminated'] for row in rows), wins_required=4,
                 phase_results=rows, native_done=ended,
                 winner=None if not complete or reward == 0 else 'p1' if reward > 0 else 'p2')
        return {'metrics': m, 'return': reward, 'steps': steps, 'success': success,
                'terminated': ended, 'truncated': complete and not ended}

    def test_threshold_is_separate_from_native_lead(self):
        for outcomes in ([1, 1, 1, -1, -1], [1, 1, 1, 1], [1, 1, 1, 1, 0], [0] * 5):
            with self.subTest(outcomes=outcomes):
                validate_metrics(self.evidence(outcomes), self.instance)

    def test_tampered_result_is_rejected(self):
        for field, value in [('p2', 1), ('win', 0), ('steps', 4001), ('terminated', 0)]:
            record = self.evidence([1, 1, 1, 1, -1])
            record['metrics']['phase_results'][0][field] = value
            with self.assertRaises(ValueError):
                validate_metrics(record, self.instance)
