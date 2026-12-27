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
TASKS = EXAM / "tasks/fishingtrouble"
sys.path[:0] = [str(EXAM / "benchmarks/fishingtrouble"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "fishingtrouble-landing-i01-standard"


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

    def test_native_day_and_read_only_queries(self):
        import os
        import adapter
        folder = Path(os.environ.get("FISHINGTROUBLE_PATH", "/opt/fishingtrouble"))
        actions = json.loads((CONTROL / "solution/route.json").read_text())
        commands = "".join(json.dumps(action) + "\n" for action in actions)
        output = subprocess.check_output(["node", str(adapter.HOST), str(folder)],
                                         input=commands, text=True)
        native = list(map(json.loads, output.splitlines()))
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        before = game.fingerprint()
        game.observe()["fish"].clear()
        game.observe()["target"]["species"] = 0
        game.frame()
        self.assertEqual(game.observe()["target"]["species"], 1)
        self.assertNotIn("sales", game.observe())
        with self.assertRaises(ValueError):
            game.step("skip")
        self.assertEqual(before, game.fingerprint())
        self.assertEqual(game.state, native[0])
        total = 0
        for action, row in zip(actions, native[1:], strict=True):
            transition = game.step(action)
            self.assertEqual(game.state, row)
            total += transition.reward
            self.assertAlmostEqual(total, game.metrics()["score"])
        self.assertTrue(game.success())
        self.assertEqual(game.metrics()["sales"], [[0, ["Basic"] * 5]])
        self.assertEqual(game.metrics()["gold"], 5)
        with self.assertRaises(ValueError):
            game.step("wait")

    def test_boost_and_idle(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        for _ in range(4):
            game.step("wait")
        self.assertTrue(game.observe()["ready"])
        game.step("up")
        self.assertEqual(game.observe()["boost"], 1)
        self.assertEqual(game.observe()["phase"], "cast")
        for _ in range(game.limit-5):
            self.assertFalse(game.step("wait").terminated)
        self.assertFalse(game.success())
        self.assertEqual(game.observe()["days"], 0)

    def test_wrong_arrow_and_day_limit(self):
        for exam in ("eel", "landing"):
            config = load(TASKS / f"fishingtrouble-{exam}-i01-standard")
            game = Adapter(config)
            self.addCleanup(game.close)
            game.step("down")
            for _ in range(30):
                if game.observe()["phase"] != "dive":
                    break
                game.step("wait")
            self.assertEqual(game.observe()["arrows"][0][1][0], "up")
            self.assertFalse(game.step("left").terminated)
            for key in ("right", "down", "use"):
                result = game.step(key)
            self.assertEqual(result.terminated, exam == "landing")
            self.assertEqual(game.observe()["status"], "LOSS" if exam == "landing" else "PLAY")
            self.assertEqual(game.metrics()["missed"], 1)
            self.assertEqual(game.metrics()["caught"], 0)
            self.assertEqual(game.metrics()["days"], 1)

    def test_equipment_and_daily_sales(self):
        task = TASKS / "fishingtrouble-tackle-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in json.loads((task / "solution/route.json").read_text()):
            game.step(action)
        m = game.metrics()
        self.assertEqual((m["line"], m["pole"]), (1, 1))
        self.assertEqual(m["earned"]-m["gold"], 63)
        result = {"metrics": m, "steps": game.steps, "terminated": True, "truncated": False,
                  "success": True, "return": 1}
        validate_metrics(result, config)
        for key, invalid in [("sales", []), ("pending", ["Basic"]), ("landed", {}),
                             ("earned", m["earned"]+1), ("ticks", 0), ("pole", 0),
                             ("caught", m["caught"]-1), ("instant", 100), ("win", 0),
                             ("species", 3), ("invested", 30), ("score", 0.9)]:
            with self.subTest(key=key), patch.dict(m, {key: invalid}), self.assertRaises(ValueError):
                validate_metrics(result, config)

    def test_partial_credit(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in json.loads((CONTROL / "solution/route.json").read_text())[:-2]:
            game.step(action)
        self.assertFalse(game.success())
        m = game.metrics()
        self.assertEqual((m["earned"], m["species"], m["invested"]), (25, 1, 0))
        self.assertEqual(m["score"], .75)
        validate_metrics({"metrics": m, "steps": game.steps, "terminated": False,
                          "truncated": False, "success": False, "return": .75}, config)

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
        cases.append((CONTROL, EXAM / "tests/benchmarks/fishingtrouble/loss.py", 0))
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
