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
TASKS = EXAM / "tasks/lllooot"
sys.path[:0] = [str(EXAM / "benchmarks/lllooot"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "lllooot-purse-i01-standard"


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

    def test_fog_gate_and_turn_clock(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        before = game.fingerprint()
        obs = game.observe()
        self.assertEqual(obs["total"], 2)
        self.assertNotIn("cells", obs)
        self.assertNotIn("seen", obs)
        self.assertFalse(any(item[2] == "Coin" for item in obs["items"]))
        obs["map"].clear()
        obs["score"] = 1
        self.assertEqual(game.fingerprint(), before)
        self.assertEqual(game.observe()["score"], 0)
        for bad in ("seeAll", "leap_wait", "up up", "nextLevel"):
            with self.assertRaises(ValueError):
                game.step(bad)
        self.assertEqual(game.fingerprint(), before)
        for _ in range(2):
            game.step("leap_up")
        obs = game.observe()
        self.assertEqual(obs["map"][obs["y"] - 1][obs["x"]], "=")
        game.step("up")
        self.assertEqual(game.steps, 3)
        self.assertEqual(game.observe()["turns"], 2)
        self.assertEqual(game.observe()["y"], obs["y"])
        game.step("leap_up")
        self.assertEqual(game.observe()["y"], obs["y"] - 2)
        self.assertEqual(game.observe()["turns"], 3)

    def test_guard_alert_and_spotting(self):
        config = load(TASKS / "lllooot-vault-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in ["leap_up"] * 3 + ["up", "leap_up", "right", "right"]:
            self.assertFalse(game.step(action).terminated)
        obs = game.observe()
        self.assertEqual(obs["spotted"], 0)
        self.assertTrue(any(g[4] == "Alerted" and g[7] for g in obs["guards"]))
        result = game.step("leap_right")
        self.assertFalse(result.terminated)
        self.assertEqual(game.observe()["status"], "PLAY")
        self.assertEqual(game.observe()["hp"], 5)
        self.assertEqual(game.observe()["spotted"], 1)
        game.step("wait")

    def test_collection_credit(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        for action in json.loads((CONTROL / "solution/route.json").read_text()):
            game.step(action)
            if game.state["loot"]:
                break
        metrics = game.metrics()
        self.assertEqual(metrics["score"], .125)
        final = {"metrics": metrics, "steps": game.steps, "terminated": False,
                 "truncated": False, "return": .125, "success": False}
        validate_metrics(final, config)
        with patch.dict(metrics, score=.5), self.assertRaises(ValueError):
            validate_metrics(final, config)

    def test_exit_and_counter_validation(self):
        task = TASKS / "lllooot-vault-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        route = json.loads((task / "solution/route.json").read_text())
        for action in route[:-1]:
            self.assertFalse(game.step(action).terminated)
        obs = game.observe()
        self.assertTrue(obs["ready"])
        self.assertTrue(obs["key"])
        self.assertEqual(obs["loot"], obs["total"])
        self.assertEqual(obs["mapped"], 100)
        self.assertFalse(obs["escaped"])
        self.assertTrue(game.step(route[-1]).terminated)
        self.assertTrue(game.success())
        self.assertEqual(game.observe()["turns"], obs["turns"])
        metrics = game.metrics()
        final = {"metrics": metrics, "steps": game.steps, "terminated": True,
                 "truncated": False, "return": 1, "success": True}
        validate_metrics(final, config)
        with patch.dict(metrics, spotted=1, score=.85 + .075, win=0):
            validate_metrics({**final, "return": .925, "success": False}, config)
        for key, bad in [("turns", game.steps), ("hp", 6), ("cells", 0),
                         ("mapped", 99), ("total", 1), ("loot", 0), ("key", 1),
                         ("escaped", 1), ("ready", False), ("spotted", 1), ("x", -1)]:
            with patch.dict(metrics, {key: bad}), self.assertRaises(ValueError):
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
        self.assertEqual(len(cases), 5)
        cases.append((CONTROL, EXAM / "tests/benchmarks/lllooot/loss.py", 0))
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
