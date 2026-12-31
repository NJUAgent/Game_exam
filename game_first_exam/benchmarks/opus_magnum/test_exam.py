"""Local Opus Magnum scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("opus-magnum-construction-i02-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_ungraded_is_not_a_loss(self):
        from score_exam import summarize
        self.assertIsNone(summarize([])["success_rate"])
        self.assertEqual(summarize([0, 1, 0, 1])["success_rate"], .5)


if __name__ == "__main__":
    unittest.main()
