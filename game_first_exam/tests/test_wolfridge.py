"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import subprocess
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
TASKS = EXAM / "tasks/wolfridge"
sys.path[:0] = [str(EXAM / "benchmarks/wolfridge"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "wolfridge-landing-i01-standard"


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

    def test_capture_equivalence(self):
        import os
        import adapter
        folder = Path(os.environ.get("WOLFRIDGE_PATH", "/opt/wolf"))
        actions = json.loads((CONTROL / "solution/route.json").read_text())
        commands = "".join(json.dumps(action) + "\n" for action in actions)
        raw = subprocess.check_output(["node", str(adapter.HOST), str(folder), str(load(CONTROL)["seed"]), "--full-mesh"],
                                      input=commands, text=True)
        rows = list(map(json.loads, raw.splitlines()))
        self.assertEqual(len(rows), len(actions) + 1)
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        self.assertEqual(game.state, rows[0])
        for button, row in zip(actions, rows[1:], strict=True):
            game.step(button)
            self.assertEqual(game.state, row)
        self.assertTrue(game.success())
        self.assertEqual(game.state["mode"], "board")
        self.assertGreater(game.state["best"], 0)
        with self.assertRaises(ValueError):
            game.step("grab")

    def test_board_falls_and_metrics(self):
        config = load(TASKS / "wolfridge-traverse-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        before = game.fingerprint()
        game.observe()["objects"].clear()
        game.observe()["target"]["distance"] = 0
        self.assertEqual(game.observe()["target"]["distance"], 5000)
        with self.assertRaises(ValueError):
            game.step("skip")
        self.assertEqual(before, game.fingerprint())
        for step in range(1, 15):
            result = game.step("jump" if step == 1 else "grab")
            if result.terminated:
                break
        self.assertFalse(result.terminated)
        self.assertGreater(game.state["crashes"], 0)
        self.assertEqual(game.observe()["status"], "PLAY")
        self.assertGreater(game.state["hp"], 0)
        metrics = game.metrics()
        final = {"metrics": metrics, "steps": step, "terminated": False,
                 "success": False, "return": metrics["performance"], "truncated": False}
        validate_metrics(final, config)
        for k, bad in [("distance", 3000), ("hp", 150), ("mode", "ski"), ("ticks", 0),
                       ("coins", 2_000), ("crashes", 0), ("best", -5), ("points", 9000)]:
            with patch.dict(metrics, {k: bad}), self.assertRaises(ValueError):
                validate_metrics(final, config)

    def test_no_idle_win(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        for _ in range(game.limit):
            if game.step("coast").terminated:
                break
        self.assertFalse(game.success())
        self.assertTrue(game.state["over"])
        self.assertGreater(game.metrics()["performance"], 0)
        self.assertGreater(game.state["distance"], 350)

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

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 5)
        cases.append((CONTROL, EXAM / "tests/benchmarks/wolfridge/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertEqual(final["reason"], "native_terminated" if expected else "agent_finished",
                                 final.get("error"))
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
