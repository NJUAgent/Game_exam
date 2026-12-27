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
TASKS = EXAM / "tasks/neverball"
sys.path[:0] = [str(EXAM / "benchmarks/neverball"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import COURSES, validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "neverball-goals-i01-standard"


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

    def test_native_values_and_controls(self):
        for family, (seconds, ticks, quota, total, bottom, goals) in COURSES.items():
            task = TASKS / f"neverball-{family}-i01-standard"
            config = load(task)
            game = Adapter(config)
            try:
                course = game.spec()["course"]
                self.assertEqual(course["limit"], seconds)
                self.assertEqual(course["bottom"], bottom)
                self.assertEqual(course["required"], quota)
                self.assertEqual(course["goals"], [[[x, 0, z], 0.75] for x, z in goals])
                self.assertEqual(config["max_steps"], (ticks + 14) // 15)
                self.assertEqual(game.metrics()["remaining_value"], total)
                self.assertFalse(game.observe()["open"])
                self.assertEqual(game.observe()["radius"], 0.25)
                self.assertEqual(len(game.spec()["action_schema"]["enum"]), 81)
                with self.assertRaises(ValueError):
                    game.step("0 -5")
                self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
                course_start = game.observe()["position"][2]
                game.step("0 -4")
                state = game.observe()
                self.assertEqual(state["ticks"], 15)
                self.assertAlmostEqual(state["tilt"][1], -9.88725, places=4)
                self.assertAlmostEqual(state["velocity"][2], -0.16567, places=4)
                self.assertLess(state["position"][2], course_start)
            finally:
                game.close()

    def test_collection_bonus(self):
        from metric_rules import score, TARGETS
        for name, target in TARGETS.items():
            quota, total = COURSES[name][2:4]
            self.assertTrue(quota < target <= total)
            self.assertGreater(score(name, quota, False), 0)
            self.assertLess(score(name, quota, True), 1)
            self.assertEqual(score(name, total, False), 0.3)
            self.assertEqual(score(name, target, True), 1)

    def test_clock_and_fall(self):
        for family, action, status in [("easy", "0 0", "TIME"), ("hole", "0 -4", "FALL")]:
            config = load(TASKS / f"neverball-{family}-i01-standard")
            game = Adapter(config)
            try:
                for step in range(1, config["max_steps"] + 1):
                    transition = game.step(action)
                    self.assertGreaterEqual(transition.reward, 0)
                    if transition.terminated:
                        break
                self.assertTrue(transition.terminated)
                self.assertFalse(game.success())
                self.assertEqual(game.metrics()["status"], status)
                self.assertEqual(game.metrics()["ticks"], 8101 if status == "TIME" else 222)
                final = {"metrics": game.metrics(), "steps": step, "return": game.score(), "success": False,
                         "terminated": True, "truncated": False}
                validate_metrics(final, config)
                final["metrics"]["status"] = "GOAL"
                with self.assertRaises(ValueError):
                    validate_metrics(final, config)
                with self.assertRaises(ValueError):
                    game.step("0 0")
            finally:
                game.close()

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 10)
        cases.append((CONTROL, EXAM / "tests/benchmarks/neverball/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertEqual(final["reason"], "native_terminated", final.get("error"))
                self.assertEqual(final["metrics"]["status"], "GOAL" if expected else "TIME")
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                if expected:
                    position = final["metrics"]["position"]
                    final["metrics"]["position"] = [100, 0.25, 100]
                    with self.assertRaises(ValueError):
                        grade(final, load(task), validate_metrics)
                    final["metrics"]["position"] = position
                    final["metrics"]["open"] = False
                    with self.assertRaises(ValueError):
                        grade(final, load(task), validate_metrics)
                    final["metrics"]["open"] = True
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
