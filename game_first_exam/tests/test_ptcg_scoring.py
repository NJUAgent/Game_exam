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


class OpponentRegression(unittest.TestCase):
    def test_memory_layers(self):
        from game_first_exam.benchmarks.ptcg.react_agent import ReActOpponent

        for harness, expected in (("react", 0), ("reflexion", 1), ("expel", 2)):
            player = ReActOpponent(harness=harness)
            player._chat = lambda *args, **kwargs: {
                "content": '{"lessons":[{"lesson":"lesson"}],"heuristics":[{"heuristic":"strategy"}]}'}
            player.reflect("history")
            player.reset()
            self.assertEqual(len(player._skills), expected)
            self.assertEqual("strategy" in player._skills_text(), harness == "expel")

    def test_failed_inference_is_not_a_local_move(self):
        from game_first_exam.benchmarks.ptcg.react_agent import ReActOpponent

        player = ReActOpponent(harness="reflexion")

        def failure(*args, **kwargs):
            raise RuntimeError("provider unavailable")

        player._chat = failure
        with self.assertRaises(RuntimeError):
            player.reflect("history")
        adapter = Adapter.__new__(Adapter)
        adapter._react_opponent = SimpleNamespace(predict=failure)
        adapter.info = {"full_state": {}}
        with self.assertRaises(RuntimeError):
            adapter._react_action(["move"])


if __name__ == '__main__':
    unittest.main()
