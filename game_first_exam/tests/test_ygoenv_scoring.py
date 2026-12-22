"""Scoring regression tests independent of the game installation."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.ygoenv.adapter import Adapter


class Scoring(unittest.TestCase):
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
