"""Local Science Birds Novelty scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("science-birds-novelty-easy-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_shot_score_cap(self):
        from score_exam import fraction
        for state, raw, expected in (("WON", 0, 1), ("LOST", 5000, .2), ("PLAYING", 15000, .4)):
            metrics = {"native_state": state, "native_level_score": raw}
            self.assertEqual(fraction(TASK.name, metrics, {}, TASK, "success"), expected)


if __name__ == "__main__":
    unittest.main()
