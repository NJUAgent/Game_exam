"""Local OpenTTD-Bench scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("openttd-bench-o1-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_distinct_control_clock(self):
        from score_exam import phase_seconds
        interval = {"started_at": "2026-01-01T01:00:00+00:00", "finished_at": "2026-01-01T01:20:00+00:00"}
        self.assertEqual(phase_seconds({"agent": interval}, "agent"), 1200)
        self.assertIsNone(phase_seconds({}, "agent"))
        interval["finished_at"] = "2026-01-01T00:00:00+00:00"
        with self.assertRaises(ValueError):
            phase_seconds({"agent": interval}, "agent")


if __name__ == "__main__":
    unittest.main()
