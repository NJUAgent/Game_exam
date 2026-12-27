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
TASKS = EXAM / "tasks/minigolfmania"
sys.path[:0] = [str(EXAM / "benchmarks/minigolfmania"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "minigolfmania-bend-i01-standard"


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

    def test_mouse_and_wait(self):
        import re
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        schema = game.spec()["action_schema"]
        self.assertEqual(game.observe()["map"]["cup"], [27, 1.5, -9])
        start = game.fingerprint()
        game.observe()["map"]["cup"].clear()
        self.assertEqual(game.fingerprint(), start)
        for command in ("putt 360 6", "putt 12 5", "putt 0 101", "putt 00 50", "putt 0 8.5",
                        "putt -1 10", "putt 0 6\n", "wait ", "reset", "putt 0 ６"):
            self.assertIsNone(re.fullmatch(schema["pattern"], command))
            with self.assertRaises(ValueError):
                game.step(command)
        self.assertEqual(game.fingerprint(), start)
        for command in ("putt 0 6", "putt 359 100", "wait"):
            self.assertIsNotNone(re.fullmatch(schema["pattern"], command))
        game.step("putt 0 50")
        self.assertEqual(game.state["mode"], "moving")
        self.assertLess(game.state["velocity"][2], 0)
        game.step("putt 90 80")
        self.assertEqual(game.metrics()["shots"], [[0, 0, 50]])
        self.assertEqual(game.state["frames"], 30)
        while game.state["mode"] == "moving":
            game.step("wait")
        self.assertFalse(game.success())
        self.assertEqual(game.observe()["score"], 0)

    def test_scores_relative_to_par(self):
        from metric_rules import score
        self.assertEqual([score(True, s, 4) for s in range(1, 8)],
                         [1, 1, 1, .8, .6, .4, .2])
        self.assertEqual(score(False, 1, 4), 0)

    def test_water_respawn_and_miss(self):
        task = TASKS / "minigolfmania-leap-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        for count in range(1, 7):
            game.step("putt 0 75")
            while game.state["mode"] == "moving":
                result = game.step("wait")
            self.assertEqual(game.state["hazards"][-1][2], "water")
            self.assertEqual(len(game.state["hazards"]), count)
            self.assertEqual(game.state["strokes"], count)
            self.assertEqual(game.state["ball"][::2], game.course_map["tee"][::2])
            self.assertEqual(result.terminated, count == 6)
        self.assertEqual(game.observe()["status"], "LOSS")
        self.assertFalse(game.success())
        self.assertIsNone(game.state["sink"])
        final = {"metrics": game.metrics(), "steps": game.steps, "terminated": True,
                 "success": False, "return": 0, "truncated": False}
        validate_metrics(final, config)
        final["metrics"]["hazards"][1][1] = 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config)

    def test_windmill_and_native_cup_evidence(self):
        task = TASKS / "minigolfmania-finale-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        route = json.loads((task / "solution/route.json").read_text())
        angle = game.observe()["windmills"][0][1]
        game.step(route[0])
        self.assertNotEqual(game.observe()["windmills"][0][1], angle)
        for action in route[1:]:
            game.step(action)
        metrics = game.metrics()
        self.assertEqual(metrics["sink"]["holeNumber"], 9)
        self.assertEqual(metrics["sink"]["scoreRelative"], -2)
        final = {"metrics": metrics, "steps": game.steps, "terminated": True,
                 "success": True, "return": 1, "truncated": False}
        validate_metrics(final, config)
        for field, value in (("frames", 0), ("strokes", 1), ("course", 1), ("ball", [0, 0, 0]),
                             ("mode", "moving"), ("sink", None), ("shots", []), ("stroke_limit", 4)):
            with patch.dict(metrics, {field: value}), self.assertRaises(ValueError):
                validate_metrics(final, config)
        metrics["shots"][1][2] = 101
        with self.assertRaises(ValueError):
            validate_metrics(final, config)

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
        self.assertEqual(len(cases), 9)
        cases.append((CONTROL, EXAM / "tests/benchmarks/minigolfmania/loss.py", 0))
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
