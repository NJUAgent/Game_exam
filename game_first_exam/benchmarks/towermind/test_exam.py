"""Local TowerMind scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("towermind-level-4-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_health_bounds(self):
        from instance_schema import exam_points
        for hp in range(21):
            self.assertEqual(exam_points(hp), 5 * hp)
        for hp in (-1, True, 21):
            with self.assertRaises(ValueError):
                exam_points(hp)


if __name__ == "__main__":
    unittest.main()
