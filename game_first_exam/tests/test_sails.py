"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import os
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
TASKS = EXAM / "tasks/sails"
sys.path[:0] = [str(EXAM / "benchmarks/sails"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import GOALS, validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "sails-dock-i01-standard"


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
    def test_release(self):
        page = Path(os.environ.get("SAILS_PATH", "/opt/sails")) / "page.html"
        script = EXAM / "tests/benchmarks/sails/check_release.cjs"
        subprocess.run(["node", str(script), str(page)], check=True)

    def test_seed_bindings(self):
        self.assertEqual(set(instance_schema.SCENARIOS), set(GOALS))
        for family, (seed, _) in instance_schema.SCENARIOS.items():
            with self.subTest(family=family):
                task = TASKS / f"{instance_schema.BENCHMARK}-{family}-i01-standard"
                config = load(task)
                self.assertEqual(config, json.loads((task / "environment/sim/instance.json").read_text()))
                self.assertEqual(config["seed"], seed)
                validate_instance(config)
                config["seed"] += 1
                with self.assertRaises(ValueError):
                    validate_instance(config)

    def test_voyage_controls(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        before = game.fingerprint()
        for move in ("sail1", "Weapons:99", "q:0", "e:301", "w:1800", "idle:1801", "w:1\n"):
            with self.assertRaises(ValueError):
                game.step(move)
        self.assertEqual(game.fingerprint(), before)
        self.assertEqual(game.frame().shape, (480, 720, 3))
        game.step("idle:120")
        view = game.observe()
        self.assertTrue(view["paused"])
        self.assertNotIn("position", view)
        self.assertNotIn("markets", view)
        game.step("idle:60")
        self.assertEqual(game.observe()["remaining"], view["remaining"])
        game.step("q:2")
        game.step("wd:5")
        self.assertGreater(game.observe()["heading"], 0)
        self.assertEqual(game.observe()["frames"], 187)

    def test_trades(self):
        task = TASKS / "sails-cape-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in json.loads((task / "solution/route.json").read_text()):
            game.step(action)
        self.assertTrue(game.success())
        self.assertEqual(game.observe()["cash"], 1874)
        self.assertEqual(game.observe()["cargo"], {"Cotton": 1, "Wheat": 1})
        final = dict(metrics=game.metrics(), steps=game.steps, success=True,
                     terminated=False, reason="policy_stop", truncated=False, **{"return": 1})
        validate_metrics(final, config)
        for key in ("stock", "cargo", "cash"):
            final["metrics"] = game.metrics()
            final["metrics"]["events"][-1]["trade"][key][1] += 1
            with self.assertRaises(ValueError):
                validate_metrics(final, config)
        with self.assertRaises(ValueError):
            game.step("q:1")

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
        self.assertEqual(len(cases), 12)
        cases.append((CONTROL, EXAM / "tests/benchmarks/sails/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                print(task.name, final["reason"], final["steps"], final["metrics"].get("cash"),
                      final["metrics"].get("frames"), flush=True)
                self.assertIn(final["reason"], ("policy_stop", "step_limit"), final.get("error"))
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
