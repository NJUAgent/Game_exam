"""Local GTAVBench scoring and delivery regressions. Run with the Harbor test environment."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE), str(ROOT / "shared/connection")]
import task_conventions as tc

TASK = tc.task_dir("gtagym-c01-n04-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):

    def test_reference_recovers_lost_reply_without_a_second_move(self):
        import contextlib
        import io
        import runpy
        from http.client import RemoteDisconnected
        from unittest.mock import patch

        class Client:
            def __init__(self):
                self.calls = []
                self.advanced = 0
                self.cached = {}

            def observe(self):
                return {"step": 0, "done": False}

            def save_image(self, *_):
                return True

            def step(self, action, expected_step, request_id=None):
                self.calls.append((action, expected_step, request_id))
                if request_id not in self.cached:
                    if expected_step != self.advanced:
                        raise AssertionError("duplicate advance")
                    self.advanced += 1
                    self.cached[request_id] = {
                        "step": self.advanced, "done": self.advanced == count,
                        "observation": {"accepted": True, "outcome": "success"},
                    }
                    raise RemoteDisconnected("response lost after committing move")
                return self.cached[request_id]

        for path in sorted(TASK.parent.glob("*/solution/reference.py")):
            with self.subTest(path=path):
                actions = path.with_name("actions.json")
                count = len(json.loads(actions.read_text())) if actions.exists() else 1
                client = Client()
                with patch("game_client.GameClient", return_value=client), contextlib.redirect_stdout(io.StringIO()):
                    runpy.run_path(str(path))
                self.assertEqual(client.advanced, count)
                self.assertEqual(len(client.calls), count * 2)
                self.assertEqual(client.calls[::2], client.calls[1::2])
                self.assertTrue(all(item[2] for item in client.calls))

    def test_reference_does_not_spin_after_permanent_disconnect(self):
        from http.client import RemoteDisconnected
        import runpy
        from unittest.mock import patch

        with patch("game_client.GameClient") as cls:
            game = cls.return_value
            game.observe.return_value = {"step": 0}
            game.step.side_effect = RemoteDisconnected("connection lost")
            with self.assertRaises(RemoteDisconnected):
                runpy.run_path(str(TASK / "solution/reference.py"))
            self.assertEqual(game.step.call_count, 4)
            self.assertTrue(all(call == game.step.call_args for call in game.step.call_args_list))

    def test_monitor_waits_for_native_readiness(self):
        import tomllib
        import yaml
        tasks = list(TASK.parent.glob("*/task.toml"))
        self.assertEqual(len(tasks), 60)
        for path in tasks:
            with self.subTest(task=path.parent.name):
                config = tomllib.loads(path.read_text())
                self.assertEqual(config["metadata"]["monitor_start_after"], "sim")
                compose = path.parent / "environment/docker-compose.yaml"
                services = yaml.safe_load(compose.read_text())["services"]
                self.assertIn("healthcheck", services["sim"])
                for service in ("main", "rcb_monitor"):
                    dep = services[service]["depends_on"]["sim"]
                    self.assertEqual(dep["condition"], "service_healthy")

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
