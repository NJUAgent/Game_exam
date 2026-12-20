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
TASKS = EXAM / "tasks/mewcat"
sys.path[:0] = [str(EXAM / "benchmarks/mewcat"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "mewcat-board01-i01-standard"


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

    def test_bad_command_is_atomic_and_observations_detached(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        start = game.fingerprint()
        game.observe()["levels"].clear()
        with self.assertRaises(ValueError):
            game.step("teleport")
        self.assertEqual(start, game.fingerprint())
        self.assertGreater(len(game.observe()["levels"]), 0)

    def test_tail_blocks_a_reverse_turn(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        body = game.observe()["body"]
        game.step("left")
        self.assertEqual(game.observe()["body"], body)
        self.assertEqual(game.metrics()["decisions"], 1)

    def test_board_transition_spends_only_the_move_to_the_exit(self):
        task = TASKS / "mewcat-board02-i01-standard"
        game = Adapter(load(task))
        self.addCleanup(game.close)
        route = json.loads((task / "solution/route.json").read_text())
        for index, action in enumerate(route, 1):
            result = game.step(action)
            if game.observe()["cleared"]:
                self.assertFalse(result.terminated)
                self.assertEqual(game.observe()["level"], 5)
                self.assertEqual(game.metrics()["decisions"], index)
                self.assertFalse(game.success())
                return
        self.fail("No board transition")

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
        cases.append((CONTROL, EXAM / "tests/benchmarks/mewcat/loss.py", 0))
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
