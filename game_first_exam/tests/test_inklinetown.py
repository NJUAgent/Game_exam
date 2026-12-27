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
TASKS = EXAM / "tasks/inklinetown"
sys.path[:0] = [str(EXAM / "benchmarks/inklinetown"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "inklinetown-settlers-i01-standard"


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

    def test_gestures_are_bounded_and_observations_are_copies(self):
        import re

        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        start = game.fingerprint()
        game.observe()["target"].clear()
        game.observe()["rows"].clear()
        self.assertEqual(game.observe()["origin"], [9, 15])
        self.assertEqual(len(game.observe()["rows"]), 31)
        self.assertTrue(game.observe()["target"])
        schema = game.spec()["action_schema"]
        for command in ("newTown", "build townhall 22 29", "trade bread buy 13",
                        "tax settlers 0", "road 1 1 y 99", "homes -1 28", "wait\nwait"):
            self.assertIsNone(re.fullmatch(schema["pattern"], command))
            with self.assertRaises(ValueError):
                game.step(command)
        self.assertEqual(start, game.fingerprint())
        self.assertFalse(game.step("build farm 27 29").terminated)
        self.assertEqual(game.observe()["notices"][0]["_tag"], "locked")
        game.step("build fishery 31 31")
        self.assertEqual(game.observe()["notices"][0]["_tag"], "noRoom")
        self.assertEqual(game.observe()["seconds"], 20)
        self.assertEqual(game.observe()["coins"], 1250)
        game.step("homes 29 28 x 5")
        self.assertEqual(len(game.observe()["houses"]), 5)
        self.assertEqual(game.observe()["stock"]["planks"], 45)

    def test_imports_are_not_production(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        for command in ("homes 29 28 x 5", "homes 29 34 x 5", "trade smoked buy 12",
                        "trade fish buy 12", "wait", "wait", "wait"):
            self.assertFalse(game.step(command).terminated)
        state = game.observe()
        self.assertGreater(state["stock"]["smoked"], 0)
        self.assertGreater(state["stock"]["fish"], 0)
        self.assertEqual(state["made"]["smoked"], 0)
        self.assertEqual(state["made"]["fish"], 0)
        self.assertFalse(game.success())
        m = game.metrics()
        self.assertTrue(0 < m["development"] < 1 / 6)
        validate_metrics({"metrics": m, "steps": 7, "success": False, "terminated": False,
                          "truncated": False, "return": m["development"]}, config)

    def test_census_production_and_crown_evidence(self):
        task = CONTROL
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        for command in json.loads((task / "solution/route.json").read_text()):
            game.step(command)
        m = game.metrics()
        final = {"metrics": m, "steps": game.steps, "terminated": True, "success": True,
                 "return": 1, "truncated": False}
        validate_metrics(final, config)
        self.assertEqual(game.observe()["status"], "WIN")
        with self.assertRaises(ValueError):
            game.step("wait")
        self.assertEqual(len(m["years"]), 6)
        self.assertEqual(m["state"], "over")
        for key, value in (("rank", 0), ("orders", 0), ("seconds", 0), ("years", []),
                           ("state", "lost"), ("development", 0.9), ("houses", [])):
            with patch.dict(m, {key: value}), self.assertRaises(ValueError):
                validate_metrics(final, config)
        with patch.dict(m["years"][0], {"food": 0}), self.assertRaises(ValueError):
            validate_metrics(final, config)
        m["census"]["citizens"] += 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config)
        self.assertNotEqual(m["census"], game.metrics()["census"])

    def test_abandonment_stops_mid_action(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in ["homes 29 28 x 5", "homes 29 34 x 5", "wait", "wait"]:
            game.step(action)
        self.assertEqual(game.observe()["census"]["settlers"], 40)
        for x, y in [(x, y) for x in range(29, 34) for y in (28, 34)]:
            result = game.step(f"pause {x} {y}")
            if result.terminated:
                break
        self.assertTrue(result.terminated)
        self.assertEqual(game.observe()["status"], "LOSS")
        self.assertEqual(game.observe()["reason"], "abandoned")
        self.assertLess(game.metrics()["seconds"], game.steps * 10)
        validate_metrics({"metrics": game.metrics(), "steps": game.steps, "success": False,
                          "terminated": True, "truncated": False, "return": 0}, config)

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
        self.assertEqual(len(cases), 2)
        cases.append((CONTROL, EXAM / "tests/benchmarks/inklinetown/loss.py", 0))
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
