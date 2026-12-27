"""Local QWOP scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("qwop-precision-stop-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_zone_visit_does_not_cross_an_exit(self):
        from metric_rules import zone_progress
        visits = list(zone_progress([8, 8.5, 9, 10.1, 10]))
        self.assertEqual(visits[-1], (5, 1, 1))
        self.assertEqual(visits[1], (2, 2, 2))


if __name__ == "__main__":
    unittest.main()
