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

    def test_failed_startup_never_submits_or_calls_the_model(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock
        import direct_player
        from agents.direct.gameplay import play

        game, decide = Mock(), Mock()
        cfg = dict(input_mode="image", profile=direct_player.PROFILE, instruction="play")
        spec = dict(protocol="game-standard/2.2", timing="action-stepped", observation_profile=direct_player.PROFILE)
        game.spec.return_value = spec
        game.status.return_value = dict(step=0, done=True)
        with TemporaryDirectory() as tmp:
            play(game, direct_player, cfg, Path(tmp), decide=decide)
            events = list(map(json.loads, (Path(tmp) / "direct.jsonl").read_text().splitlines()))
        self.assertEqual([r["event"] for r in events], ["start", "end"])
        self.assertEqual((events[1]["reason"], events[1]["step"]), ("environment_error", 0))
        for status in [dict(step=1, done=True), dict(step=0, done=False)]:
            game.status.return_value = status
            with TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "Incompatible service"):
                play(game, direct_player, cfg, Path(tmp), decide=decide)
        game.status.return_value = dict(step=0, done=True)
        game.spec.return_value = dict(spec, capabilities=None)
        with TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "Incompatible service"):
            play(game, direct_player, cfg, Path(tmp), decide=decide)
        game.observe.assert_not_called()
        game.step.assert_not_called()
        decide.assert_not_called()

    def test_visual_submission_recovers_receipt_once(self):
        from http.client import IncompleteRead, RemoteDisconnected
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock, patch
        import direct_player
        from agents.direct.gameplay import play

        action = '{"keys":[],"wait_seconds":0.2}'
        cfg = dict(input_mode="image", profile=direct_player.PROFILE, model_name="fixed",
                   instruction="play", timeout=3, max_tokens=128)
        game = Mock()
        game.spec.return_value = dict(protocol="game-standard/2.2", timing="action-stepped",
                                     observation_profile=direct_player.PROFILE, capabilities={"action_mode": "text"},
                                     action_schema={"type": "string", "pattern": ".+", "max_length": 3500})
        view = dict(accepted=None, outcome=None, image_png_base64="iVBORw0KGgo=")
        game.observe.return_value = dict(step=0, steps_remaining=300, done=False, time_left_s=60, observation=view)
        decide = Mock(return_value=dict(text=action, finish_reason="stop"))
        applied = {}

        def submit(payload, expected_step, request_id):
            self.assertEqual((payload, expected_step), (action, 0))
            if request_id not in applied:
                self.assertFalse(applied, "new ID would apply the same action twice")
                applied[request_id] = dict(step=1, done=True)
                raise RemoteDisconnected("original response lost")
            return applied[request_id]

        game.step.side_effect = submit
        with TemporaryDirectory() as tmp:
            play(game, direct_player, cfg, Path(tmp), decide=decide)
            rows = list(map(json.loads, (Path(tmp) / "direct.jsonl").read_text().splitlines()))
        self.assertEqual([r["event"] for r in rows], ["start", "decision", "accepted", "end"])
        self.assertEqual(rows[1]["request_id"], rows[2]["request_id"])
        self.assertEqual(list(applied), [rows[1]["request_id"]])
        self.assertEqual(game.step.call_count, 2)
        decide.assert_called_once()

        for error, expected in [(IncompleteRead(b""), 4), (ValueError("illegal action"), 1)]:
            game.step.reset_mock()
            game.step.side_effect = error
            with TemporaryDirectory() as tmp, self.assertRaises(type(error)):
                play(game, direct_player, cfg, Path(tmp), decide=decide)
            self.assertEqual(game.step.call_count, expected)
            self.assertEqual(game.step.call_args_list, [game.step.call_args] * expected)

        now = [0.0]

        def disconnect_at_deadline(*args, **kwargs):
            now[0] = 60.0
            raise RemoteDisconnected("expired")

        game.step.reset_mock()
        game.step.side_effect = disconnect_at_deadline
        with patch("agents.direct.gameplay.time.monotonic", side_effect=lambda: now[0]), \
                TemporaryDirectory() as tmp, self.assertRaises(RemoteDisconnected):
            play(game, direct_player, cfg, Path(tmp), decide=decide)
        game.step.assert_called_once()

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

    def test_gpu_motorcycle_memory_is_scoped_to_the_simulator(self):
        import tempfile
        from rendering import gpu_copy

        for name, expected in (("c03-n06", 12), ("c03-n01", 6)):
            source = tc.task_dir(f"gtagym-{name}-standard")
            cpu = tc.task_caps(source)
            digest = tc.digest(source)
            self.assertEqual(cpu["sim"]["memory_gb"], 6)
            for backend in ("nvidia", "wsl"):
                with self.subTest(name=name, backend=backend), tempfile.TemporaryDirectory() as tmp:
                    staged = gpu_copy(source, tmp, backend)
                    caps = tc.task_caps(staged)
                    self.assertEqual(caps["main"], cpu["main"])
                    self.assertEqual(caps["sim"]["memory_gb"], expected)
                    self.assertEqual(caps["sim"]["gpu_memory_gb"], 8)
                    self.assertEqual(tc.resource_rule_errors(staged, caps, None), [])
                    monitor = json.loads((staged / "environment/rcb_monitor/limits.json").read_bytes())
                    self.assertEqual(monitor, json.loads((staged / "tests/rcb_limits.json").read_bytes()))
                    self.assertEqual(monitor["caps"]["sim"]["memory_gb"], expected)
                    self.assertEqual(monitor["scope_services"], ["main"])
                    self.assertEqual(tc.digest(staged), (staged / "DIGEST").read_text().strip())
                    self.assertEqual(tc.digest(source), digest)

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
