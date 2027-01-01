"""Local Little Alchemy 2 scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("little-alchemy2-exploration-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_exact_milestone_is_not_an_extra_turn(self):
        from metric_rules import validate_metrics
        for size, score in ((50, 57.5), (100, 100)):
            values = ["water", "fire", "air", "earth"] + (["metal"] if size == 100 else [])
            values += ["e" + str(i) for i in range(size - len(values))]
            m = dict(discoveries=size - 4, inventory_size=size, attempts=100,
                     inventory=sorted(values), achieved=[], points=score)
            final = {"metrics": m, "steps": 100, "return": size - 4, "success": score == 100,
                     "terminated": False, "truncated": False}
            validate_metrics(final, {"targets": {}})
            m["attempts"] = final["steps"] = 45
            with self.assertRaises(ValueError):
                validate_metrics(final, {"targets": {}})

    def test_first_credit_only_on_next_accepted_action(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        # Only state_hash depends on the image stack. This case exercises text transitions.
        with patch.dict(sys.modules, {"encoding": SimpleNamespace(state_hash=None)}):
            from adapter import Adapter

        class Game:
            def __init__(self, size):
                self.inventory = {"a", "b", *("item" + str(i) for i in range(size - 2))}

            def check_goals(self):
                if len(self.inventory) >= 50:
                    self.inventory.add("metal")
                if len(self.inventory) >= 100:
                    self.inventory.add("time")

            def check_combination(self, a, b):
                self.inventory.add("new")
                return 1, "new", "match"

        for size, key in ((49, "metal"), (99, "time")):
            for limit in (1, 2):
                game = object.__new__(Adapter)
                game._closed, game._targets, game._game = False, {}, Game(size)
                if size == 99:
                    game._game.inventory.remove("item2")
                    game._game.inventory.add("metal")
                game._initial_size, game._attempts, game._limit = 4, 0, limit
                self.assertEqual(game.step("a+b").reward, 1)
                ready = game.observe()
                self.assertEqual(ready, game.observe())
                self.assertNotIn(key, ready["inventory"])
                self.assertEqual(ready["last"]["next_unlocks"], [key] if limit == 2 else [])
                if limit == 2:
                    with self.assertRaises(ValueError):
                        game.step("invalid")
                    self.assertEqual(game.observe(), ready)
                    self.assertEqual(game.step(key + "+b").reward, 1)
                    self.assertIn(key, game.observe()["inventory"])


if __name__ == "__main__":
    unittest.main()
