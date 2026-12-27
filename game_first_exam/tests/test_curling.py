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
TASKS = EXAM / "tasks/curling"
sys.path[:0] = [str(EXAM / "benchmarks/curling"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from events import ATTEMPTS, LIMITS, MEDALS, PAIRS, medal_for
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "curling-button-i01-standard"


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

    def test_medal_boundaries(self):
        self.assertEqual(set(LIMITS), {event for pair in PAIRS.values() for event in pair})
        for event, limits in LIMITS.items():
            with self.subTest(event=event):
                self.assertTrue(0 < limits[0] < limits[1] < limits[2])
                for name, value in zip(MEDALS, limits):
                    self.assertEqual(medal_for(event, value), name)
                self.assertEqual(medal_for(event, limits[2] + 0.001), "none")

    def test_partial_medal(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in ("aim -810", "arm", "charge 0", "release", "coast 9999"):
            game.step(action)
        self.assertEqual(game.observe()["last"]["medal"], "silver")
        self.assertEqual(game.metrics()["medal_score"], 0.25)
        for action in ("weight peel", "arm", "charge 70", "release", "coast 9999"):
            game.step(action)
        self.assertEqual(game.metrics()["medal_score"], 0.25)
        with self.assertRaises(ValueError):
            game.step("0 500 1")

    def test_charge_cancel_and_live_travel(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        initial = game.observe()
        game.step("release")
        self.assertFalse(game.observe()["applied"])
        game.step("right")
        self.assertAlmostEqual(game.observe()["sheet"]["aim"], 0.08)
        game.step("left")
        game.step("arm")
        self.assertEqual(game.observe()["sheet"]["phase"], "charge-ready")
        game.step("charge 1")
        self.assertAlmostEqual(game.observe()["sheet"]["charge"], 0.45 + 0.8 / 120)
        game.step("cancel")
        self.assertEqual(game.observe()["sheet"]["phase"], "aim")
        game.step("arm")
        game.step("charge 6")
        game.step("charge 3")
        game.step("release")
        self.assertEqual(game.observe()["sheet"]["phase"], "travel")
        game.step("coast 1")
        game.step("sweep 2")
        self.assertEqual(game.observe()["sheet"]["travel_frames"], 3)
        self.assertEqual(game.observe()["attempts_left"], initial["attempts_left"])
        self.assertIsNone(game.observe()["last"])
        self.assertEqual(game.score(), 0)
        game.step("coast 9999")
        self.assertGreater(game.observe()["last"]["travel_frames"], 3)
        self.assertEqual(game.observe()["attempts_left"], ATTEMPTS["button"] - 1)

    def test_too_few_actions_for_a_delivery(self):
        config = load(CONTROL)
        with tempfile.TemporaryDirectory() as directory:
            final = play(CONTROL, CONTROL / "solution/solve.py", Path(directory))
            final["metrics"]["shots"][0][0]["step"] = 3
            with self.assertRaisesRegex(ValueError, "settlement step"):
                grade(final, config, validate_metrics)

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 10)
        cases.append((CONTROL, EXAM / "tests/benchmarks/curling/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("policy_stop", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                # Moving the bronze cut up keeps every winning medal unchanged.
                # The verifier must still reject the altered threshold itself.
                for shots in final["metrics"]["shots"]:
                    cuts = shots[0]["cuts"]
                    original = cuts["bronze"]
                    cuts["bronze"] = original + 0.01
                    with self.assertRaisesRegex(ValueError, "frozen challenge"):
                        grade(final, load(task), validate_metrics)
                    cuts["bronze"] = original
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
