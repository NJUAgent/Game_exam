"""Replay every frozen Academy goal with the native rendering engine."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "benchmarks/football")]
from adapter import Adapter
from metric_rules import validate_metrics


class FootballNativeTests(unittest.TestCase):
    def test_frozen_academy_goals(self):
        for task in sorted((ROOT / "tasks/football").glob("*/task.toml")):
            with self.subTest(task=task.parent.name):
                instance = json.loads((task.parent / "tests/instance.json").read_text())
                actions = json.loads((task.parent / "solution/actions.json").read_text())
                game = Adapter(instance)
                try:
                    initial = game.fingerprint()
                    self.assertEqual(initial, instance["initial_state_sha256"])
                    self.assertEqual(game.frame().shape[-1], 3)
                    self.assertEqual(game.fingerprint(), initial)
                    total = 0.0
                    for index, action in enumerate(actions, start=1):
                        transition = game.step(action)
                        total += transition.reward
                        self.assertFalse(transition.truncated)
                        self.assertEqual(transition.terminated, index == len(actions))
                    self.assertTrue(game.success())
                    validate_metrics({"metrics": game.metrics(), "return": total,
                                      "success": game.success()}, instance)
                finally:
                    game.close()


if __name__ == "__main__":
    unittest.main()
