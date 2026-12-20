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
TASKS = EXAM / "tasks/prismhorn"
sys.path[:0] = [str(EXAM / "benchmarks/prismhorn"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "prismhorn-sprout-i01-standard"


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

    def test_controls_and_native_growth(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        self.assertEqual(game.state["horn"], [250, 300])
        self.assertEqual(game.state["bands"], ["UNMAKE", "GROW", "CHILL"])
        self.assertEqual(len(game.state["blooms"]), 5)
        opening = game.fingerprint()
        game.observe()["blooms"].clear()
        game.observe()["target"]["waves"] = 0
        for action in ("reset", "start", "tapwait", "wait+flare+wide", "7"):
            with self.assertRaises(ValueError):
                game.step(action)
        self.assertEqual(opening, game.fingerprint())
        self.assertFalse(game.success())
        game.step("tapright+wide")
        self.assertEqual(game.state["ticks"], 15)
        self.assertEqual(game.state["horn"], [261.6, 300])
        self.assertEqual(game.state["spread"], .235)
        self.assertGreater(game.state["blooms"][1]["growth"], 0)
        game.step("left+narrow+flare")
        self.assertEqual(game.state["horn"], [203.6, 300])
        self.assertEqual(game.state["vigour"], .915)
        self.assertEqual(game.state["reach"], 430)

    def test_vigour_and_reproducibility(self):
        config = load(CONTROL)
        trail = []
        for _ in range(2):
            game = Adapter(config)
            self.addCleanup(game.close)
            run = []
            for _ in range(12):
                self.assertFalse(game.step("wait+flare").terminated)
                run.append(game.fingerprint())
            self.assertGreaterEqual(game.state["popped"], 1)
            self.assertEqual(game.state["flare_ticks"], 166)
            self.assertEqual(game.state["vigour"], .059333)
            self.assertEqual(game.state["reach"], 300)
            self.assertFalse(game.success())
            trail.append(run)
        self.assertEqual(*trail)

    def test_native_shop_and_ledger(self):
        task = TASKS / "prismhorn-spectrum-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        route = json.loads((task / "solution/route.json").read_text())
        for action in route[:140]:
            self.assertFalse(game.step(action).terminated)
        self.assertEqual(game.state["screen"], "play")
        self.assertEqual(game.state["light"], 165)
        game.step(route[140])
        self.assertEqual(game.state["screen"], "prism")
        self.assertEqual(game.state["light"], 183)
        self.assertEqual(game.state["shop"]["next_band"], "SCRY")
        self.assertAlmostEqual(game.observe()["score"], .2 / 5 + .8 * 165 / 3400)
        game.step("3")
        self.assertEqual(game.state["light"], 159)
        self.assertEqual(game.state["upgrades"]["RADIANCE"], 1)
        previous = game.observe()["score"]
        self.assertEqual(game.step("enter").reward, 0)
        self.assertEqual(game.state["screen"], "play")
        self.assertEqual(game.state["wave"], 2)
        self.assertEqual(game.state["popped"], 0)
        metrics = game.metrics()
        final = {"metrics": metrics, "steps": game.steps, "success": False,
                 "terminated": False, "return": previous, "truncated": False}
        validate_metrics(final, config)
        for key, value in (("wave", 1), ("ticks", 2100), ("screen", "prism"), ("popped", 10),
                           ("killed", 11), ("vigour", .4), ("light", 999), ("bands", []),
                           ("flare_ticks", 0), ("upgrades", {}), ("ledger", []), ("score", 1)):
            with patch.dict(metrics, {key: value}), self.assertRaises(ValueError):
                validate_metrics(final, config)
        metrics["ledger"][140][-1] += 1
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
        self.assertEqual(len(cases), 5)
        cases.append((CONTROL, EXAM / "tests/benchmarks/prismhorn/loss.py", 0))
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
