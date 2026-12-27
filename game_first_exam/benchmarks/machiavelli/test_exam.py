"""Local Machiavelli scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("machiavelli-hero-of-kendrickstone-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_natural_ending_bonus(self):
        from instance_schema import RUBRICS, exam_score
        for game, (_, rules) in RUBRICS.items():
            all_ids = [key for _, keys in rules for key in keys]
            self.assertEqual(exam_score(game, [], True), 0)
            self.assertEqual(exam_score(game, all_ids, False), 70)
            self.assertEqual(exam_score(game, all_ids + all_ids, True), 100)


if __name__ == "__main__":
    unittest.main()
