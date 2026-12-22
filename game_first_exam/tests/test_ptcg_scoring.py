"""Scoring regression tests independent of the game installation."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.ptcg.adapter import Adapter
from game_first_exam.benchmarks.ptcg.metric_rules import validate_metrics


class Scoring(unittest.TestCase):
    def test_automatic_replies(self):
        a = Adapter.__new__(Adapter)
        a.steps, a.return_, a.done = 0, 0.0, False
        a._observations = []
        a.PlayerId = SimpleNamespace(PLAYER1=1)
        a.info = {'turn': 1, 'raw_available_actions': ['a']}
        replies = iter([(None, 0.5, False, {'turn': 2}),
                        (None, -0.25, False, {'turn': 2}),
                        (None, 1.0, True, {'winner': 1})])
        a.env = SimpleNamespace(step=lambda action: next(replies), observe=lambda seat: {})
        a._opponent_action = lambda: 'reply'
        a._write_replay_html = a._reflect_post_game = lambda: None
        step = a.step('0')
        self.assertEqual(step.reward, 1.25)
        self.assertEqual(a.steps, 1)
        final = dict(success=a.success(), terminated=step.terminated, steps=1,
                     metrics=a.metrics(), **{'return': step.reward})
        self.assertTrue(final['success'])
        validate_metrics(final, {})
        final['terminated'] = False
        with self.assertRaises(ValueError):
            validate_metrics(final, {})


if __name__ == '__main__':
    unittest.main()
