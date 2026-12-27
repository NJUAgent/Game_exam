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
TASKS = EXAM / "tasks/hotproperty"
sys.path[:0] = [str(EXAM / "benchmarks/hotproperty"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "hotproperty-alarm-i01-standard"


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

    def test_flight_and_held_input(self):
        config = load(TASKS / "hotproperty-nightwatch-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        initial = game.fingerprint()
        self.assertEqual(game.state["heli"], [480, 110])
        self.assertEqual(game.state["bucket"], [480, 154])
        self.assertEqual(game.state["water"], 200)
        self.assertEqual(game.state["fires"][0]["id"], 77)
        game.observe()["fires"].clear()
        game.observe()["target"]["extinguished"] = 0
        for bad in ("restart", "drop", "up+left", "tapleft+right", "down+down"):
            with self.assertRaises(ValueError):
                game.step(bad)
        self.assertFalse(game.success())
        self.assertEqual(game.fingerprint(), initial)
        game.step("halfleft")
        self.assertLess(game.state["bucket"][0], game.state["heli"][0])
        game.step("wait+drop")
        self.assertEqual(game.state["water"], 161)
        self.assertGreater(len(game.state["drops"]), 0)
        self.assertFalse(game.step("wait").terminated)
        self.assertFalse(game.step("wait").terminated)
        self.assertEqual(game.state["saved"], 2740)
        self.assertEqual(game.state["active"], 0)
        m = game.metrics()
        self.assertAlmostEqual(m["rescue_score"], (50 * 2740 / 60000 + 30 / 18) / 100)
        partial = {"metrics": m, "steps": 4, "terminated": False, "truncated": False,
                   "success": False, "return": m["rescue_score"]}
        validate_metrics(partial, config)
        with patch.dict(m, {"rescue_score": 1}), self.assertRaises(ValueError):
            validate_metrics(partial, config)

    def test_river_and_supply_accounting(self):
        task = TASKS / "hotproperty-nightwatch-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        total = 0
        for action in json.loads((task / "solution/route.json").read_text()):
            total += game.step(action).reward
        self.assertTrue(game.success())
        m = game.metrics()
        self.assertGreater(m["upgraded_at"], 0)
        self.assertGreater(m["river_litres"], 500)
        self.assertEqual(m["capacity"], 240)
        self.assertAlmostEqual(total, 1)
        final = {"metrics": m, "steps": game.steps, "terminated": True,
                 "truncated": False, "success": True, "return": total}
        validate_metrics(final, config)
        for key, value in (("upgraded_at", 0), ("water", 200), ("river_litres", 586),
                           ("capacity", 200), ("supply_gain", 0), ("level", 1), ("saved", 0),
                           ("at_risk", 100), ("extinguished", 0), ("end", "lost"), ("ticks", 1)):
            with patch.dict(m, {key: value}), self.assertRaises(ValueError):
                validate_metrics(final, config)
        m["awards"][0][2] = 0
        with self.assertRaises(ValueError):
            validate_metrics(final, config)
        self.assertEqual(game.metrics()["awards"][0][2], 2740)

    def test_half_value_loss_stops_mid_action(self):
        config = load(TASKS / "hotproperty-nightwatch-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        for _ in range(config["max_steps"]):
            if game.step("wait").terminated:
                break
        self.assertFalse(game.success())
        self.assertEqual(game.state["end"], "lost")
        self.assertEqual(game.state["ticks"], 3396)
        self.assertLess(game.state["ticks"], game.steps * 30)
        self.assertGreaterEqual(game.state["lost"] * 2, game.state["total"])
        final = {"metrics": game.metrics(), "steps": game.steps, "terminated": True,
                 "truncated": False, "success": False, "return": 0}
        validate_metrics(final, config)
        with self.assertRaises(ValueError):
            game.step("wait")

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
        cases.append((CONTROL, EXAM / "tests/benchmarks/hotproperty/loss.py", 0))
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
