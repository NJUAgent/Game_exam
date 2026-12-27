"""Local ReconChess scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("reconchess-belief-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_draw_and_inconsistent_win(self):
        from metric_rules import validate_metrics
        metrics = dict(success=0, winner=None, win_reason="TURN_LIMIT", native_plies=240)
        final = {"metrics": metrics, "terminated": True, "success": False, "return": 0}
        validate_metrics(final, {"color": "white"})
        metrics["winner"] = "white"
        with self.assertRaises(ValueError):
            validate_metrics(final, {"color": "white"})


if __name__ == "__main__":
    unittest.main()
