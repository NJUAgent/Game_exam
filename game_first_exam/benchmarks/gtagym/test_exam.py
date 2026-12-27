"""Local GTAVBench scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("gtagym-c01-n04-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):
    def test_launcher_and_restricted_wsl(self):
        import subprocess
        from unittest.mock import patch
        import run_exam
        name = "gtagym-c10-n01-standard"
        listing = subprocess.check_output([sys.executable, str(HERE / "run_exam.py"),
                                            "--renderer", "cpu", "-i", name, "--list"], text=True)
        self.assertEqual(listing.strip(), name)
        with patch.object(Path, "exists", return_value=True), patch.object(Path, "is_dir", return_value=True), \
                patch.dict("os.environ", {"GAME_NETWORK": "restricted"}):
            self.assertEqual(run_exam.select_renderer("auto", TASK)[0], "cpu")
            with self.assertRaises(SystemExit):
                run_exam.select_renderer("gpu", TASK)


if __name__ == "__main__":
    unittest.main()
