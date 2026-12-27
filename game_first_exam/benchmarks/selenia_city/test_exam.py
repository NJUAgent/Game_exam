"""Local Selenia City scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("selenia-city-balance-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_reference_ceiling(self):
        from score_exam import TARGETS, fraction
        for task, top in TARGETS.items():
            for raw, expected in ((0, 0), (top, 1), (top + 1, 1)):
                self.assertEqual(fraction(task, {"native_score": raw}, {}, TASK, "success"), expected)


if __name__ == "__main__":
    unittest.main()
