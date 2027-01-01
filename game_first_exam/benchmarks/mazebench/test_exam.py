"""Local MazeBench scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("mazebench-connected-world-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_duplicate_credit_rejected(self):
        from metric_rules import validate_metrics
        metrics = dict(gems_collected=1, rooms_visited=1, action_count=4, rejected_commands=0,
                       credits=[[1, 1]], game_status="playing")
        final = {"metrics": metrics, "steps": 4, "return": 1, "success": False, "terminated": False,
                 "truncated": False, "budget_exhausted": False}
        validate_metrics(final, INSTANCE)
        metrics["credits"].append([1, 1])
        with self.assertRaises(ValueError):
            validate_metrics(final, INSTANCE)


if __name__ == "__main__":
    unittest.main()
