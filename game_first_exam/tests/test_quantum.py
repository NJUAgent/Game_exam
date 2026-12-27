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
TASKS = EXAM / "tasks/quantum"
sys.path[:0] = [str(EXAM / "benchmarks/quantum"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter, Board, KINDS
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "quantum-primer-i01-standard"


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

    def test_unrestricted_placement_and_rotation(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        before = game.observe()
        self.assertEqual(before["stock"], {"mirror": 1, "splitter": 0, "glass": 0})
        self.assertNotIn("sockets", before)
        game.step("place mirror 0 0")
        game.step("place mirror 1 0")  # Empty stock.
        self.assertEqual(game.observe()["grid"][0], "=.D..")
        game.step("move 0 0 2 0")  # Frozen detector is occupied.
        game.step("rotate 2 0")
        self.assertEqual(game.observe()["grid"][0], "=.D..")
        for symbol in "/|\\=":
            game.step("rotate 0 0")
            self.assertEqual(game.observe()["grid"][0][0], symbol)
        game.step("move 0 0 0 0")
        game.step("move 0 0 2 2")
        self.assertEqual(game.observe()["grid"][2], ">./..")
        game.step("move 2 2 -1 0")
        self.assertEqual(game.observe()["stock"], before["stock"])
        game.step("place mirror 2 2")
        self.assertEqual(game.observe()["grid"][2][2], "=")
        game.step("return 2 2")
        self.assertEqual(game.observe()["grid"], before["grid"])
        self.assertEqual(game.observe()["stock"], before["stock"])
        self.assertEqual(game.observe()["fixed"], before["fixed"])
        with self.assertRaises(ValueError):
            game.step("a")

    def test_inventory_is_conserved_on_all_boards(self):
        source = EXAM / "benchmarks/quantum/boards.json"
        for levels in json.loads(source.read_text()).values():
            self.assertEqual(len(levels), 4)
            for recipe in levels:
                board = Board(recipe)
                empty = [(x, y) for y, row in enumerate(board.fixed)
                         for x, symbol in enumerate(row) if symbol == "."]
                for kind, count in recipe["stock"].items():
                    for _ in range(count):
                        x, y = empty.pop()
                        self.assertTrue(board.edit(f"place {kind} {x} {y}"))
                        self.assertEqual(KINDS[board.grid[y][x]], kind)
                        self.assertTrue(board.edit(f"rotate {x} {y}"))
                    self.assertEqual(board.stock[kind], 0)
                for y, row in enumerate(board.fixed):
                    for x, symbol in enumerate(row):
                        if symbol == "." and board.grid[y][x] != ".":
                            self.assertTrue(board.edit(f"return {x} {y}"))
                self.assertEqual(board.rows(), recipe["grid"])
                self.assertEqual(board.stock, recipe["stock"])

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

    def test_progress_survives_time_limit_and_is_verified(self):
        config = load(CONTROL)
        route = json.loads((CONTROL / "solution/route.json").read_text())
        with tempfile.TemporaryDirectory() as output:
            game = Game.open(Adapter, config, None, Path(output), wall_clock=60)
            try:
                for i, action in enumerate(route[:route.index("fire") + 1]):
                    game.submit({"action": action, "expected_step": i, "request_id": str(i)})
                game.started -= 61
                self.assertTrue(game.observe()["done"])
                self.assertEqual(game.final["reason"], "time_limit")
                verdict = grade(game.final, config, validate_metrics)
                self.assertEqual(verdict["primary_score"], 0.25)
                self.assertFalse(verdict["success"])
                game.final["metrics"]["fraction_cleared"] = 1
                with self.assertRaises(ValueError):
                    grade(game.final, config, validate_metrics)
            finally:
                game.close()

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 8)
        cases.append((CONTROL, EXAM / "tests/benchmarks/quantum/loss.py", 0))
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
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
