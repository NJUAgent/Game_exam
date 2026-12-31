"""Local Screeps scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("screeps-allocate-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_schedule_permutations(self):
        from itertools import permutations, product
        from run_exam import VARIANTS, PACKAGES, ROUNDS, new_schedule, selection
        plan = new_schedule()
        for a, b, c in product(permutations(ROUNDS), permutations(ROUNDS), permutations(VARIANTS.values())):
            plan.update(transport=list(a), allocation=list(b), layouts=list(c))
            rounds = [selection(plan, i) for i in ROUNDS]
            self.assertTrue(all(len(r) == 9 and len(set(r) & VARIANTS.keys()) == 1 for r in rounds))
            self.assertEqual(set().union(*rounds), set(PACKAGES))
        plan["allocation"] = [1, 1, 3]
        with self.assertRaises(ValueError):
            selection(plan, 1)


if __name__ == "__main__":
    unittest.main()
