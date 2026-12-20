"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import runpy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/mission404"
sys.path[:0] = [str(EXAM / "benchmarks/mission404"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "mission404-dive-i01-standard"


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


def play(task, script, output):
    config = load(task)
    game = Game.open(Adapter, config, None, output)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.game = game
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            client = GameClient(f"http://127.0.0.1:{server.server_port}", startup_timeout=3)
            with patch("game_client.GameClient", return_value=client):
                runpy.run_path(str(script), run_name="__main__")
        finally:
            server.shutdown()
            worker.join()
            game.close()
    return json.loads((output / "final.json").read_text())


class NativeTests(unittest.TestCase):
    def test_opening(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        game.spec()
        game.observe()
        self.assertEqual(game.frame().shape[2], 3)
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        config["seed"] += 1
        with self.assertRaises(ValueError):
            validate_instance(config)

    def test_expired_session_cannot_win(self):
        task = sorted(TASKS.glob("*-standard"))[-1]
        with tempfile.TemporaryDirectory() as directory:
            config = load(task)
            game = Game.open(Adapter, config, None, Path(directory), wall_clock=1)
            try:
                game.observe()
                game.started -= 2
                self.assertTrue(game.observe()["done"])
                self.assertEqual(game.final["reason"], "time_limit")
                verdict = grade(game.final, config, validate_metrics)
                self.assertTrue(verdict["result_valid"])
                self.assertEqual(verdict["primary_score"], 0)
            finally:
                game.close()

    def test_last_card_on_native_expiry_frame(self):
        task = TASKS / "mission404-cavern-i01-standard"
        config = load(task)
        route = json.loads((task / "solution/route.json").read_text())
        # Place the final pickup and oxygen expiry on the same native frame.
        commands = route[:40] + ["space+" + move for move in route[40:]]
        commands[45:45] = ["wait"] * 29
        with tempfile.TemporaryDirectory() as output:
            game = Game.open(Adapter, config, None, Path(output))
            try:
                for step, action in enumerate(commands):
                    game.submit({"action": action, "expected_step": step, "request_id": str(step)})
                final = game.final
                m = final["metrics"]
                self.assertEqual((final["steps"], m["frames"], m["outcome"]), (109, 1936, "lost"))
                self.assertEqual((m["collected"], m["target"], m["oxygen"]), (4, 4, 0))
                verdict = grade(final, config, validate_metrics)
                self.assertTrue(verdict["result_valid"])
                self.assertFalse(verdict["success"])
                self.assertEqual(verdict["primary_score"], 0.5)
                for key, value in [("oxygen", 1), ("frames", 1935), ("outcome", "active")]:
                    with self.subTest(key=key):
                        original = m[key]
                        m[key] = value
                        with self.assertRaises(ValueError):
                            grade(final, config, validate_metrics)
                        m[key] = original
            finally:
                game.close()

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 10)
        cases.append((CONTROL, EXAM / "tests/benchmarks/mission404/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
