"""Local FM-Bench scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("fm-bench-elite-league-i02-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_incomplete_and_out_of_range_trials(self):
        from score_exam import score
        self.assertFalse(score([])["complete"])
        with self.assertRaises(ValueError):
            score([], attempts=3)


if __name__ == "__main__":
    unittest.main()
