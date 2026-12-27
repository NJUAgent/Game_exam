"""Local Powderworld scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("powderworld-build-kangaroo-bridge-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_wait_baseline_and_reference(self):
        from score_exam import percentage
        curve = {"baseline": 100, "reference": 300}
        for total, expected in ((0, 0), (100, 0), (200, 50), (300, 100), (301, 100)):
            self.assertEqual(percentage([total], curve), expected)


if __name__ == "__main__":
    unittest.main()
