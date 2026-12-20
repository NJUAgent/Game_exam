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
TASKS = EXAM / "tasks/sails"
sys.path[:0] = [str(EXAM / "benchmarks/sails"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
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

    def test_roundtrip(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        game.step("Tools:99")
        self.assertGreater(game.observe()["cash"], 0)
        self.assertLess(game.observe()["cash"], 2000)
        game.step("Tools:-99")
        self.assertEqual(game.observe()["cash"], 2000)

    def test_delivery_deadline(self):
        config = load(TASKS / "sails-bay-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        due = game.observe()["due"]
        for turn in range(1, due + 1):
            self.assertEqual(game.step("sail0").terminated, turn == due)
        self.assertFalse(game.success())
        with self.assertRaises(ValueError):
            game.step("sail1")

    def test_ordered_sales_ledger(self):
        task = TASKS / "sails-bay-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        actions = json.loads((task / "solution/route.json").read_text())
        for action in actions:
            game.step(action)
        self.assertTrue(game.success())
        self.assertEqual(game.observe()["delivery_steps"], [5])
        final = dict(metrics=game.metrics(), steps=len(actions), success=True,
                     terminated=True, truncated=False, **{"return": 1})
        validate_metrics(final, config)
        final["metrics"]["delivery_steps"][0] += 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config)
        final["metrics"] = game.metrics()
        final["metrics"]["cash"] += 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config)

    def test_net_delivery_and_unsettled_hold(self):
        game = Adapter(load(TASKS / "sails-coast-i01-standard"))
        self.addCleanup(game.close)
        for port in (6, 3, 5, 2, 4, 1, 0):
            game.step(f"sail{port}")
        self.assertEqual(game.observe()["phase"], "trade")
        empty = {"profits": {}, "units": 0, "suppliers": [], "customers": []}
        for action in ("Cotton:99", "Cotton:-99", "Cotton:99"):
            game.step(action)
            self.assertEqual(game.observe()["ledger"], empty)
        game.step("sail6")
        game.step("Cotton:-99")
        closed = {"profits": {"Cotton": 110}, "units": 5, "suppliers": [0], "customers": [6]}
        self.assertEqual(game.observe()["ledger"], closed)
        game.step("Cotton:99")
        self.assertEqual(game.observe()["ledger"], empty)
        game.step("Cotton:-99")
        self.assertEqual(game.observe()["ledger"], closed)

    def test_portfolio_ranks_and_port_coverage(self):
        from metric_rules import portfolio_met

        book = {"profits": {"Cotton": 450, "Tools": 1000}, "units": 20,
                "suppliers": [0, 1, 2], "customers": [3, 4]}
        self.assertTrue(portfolio_met(book, "cape"))
        self.assertFalse(portfolio_met({**book, "profits": {"Tools": 5000}}, "cape"))
        self.assertFalse(portfolio_met({**book, "units": 19}, "cape"))
        self.assertFalse(portfolio_met({**book, "customers": [2, 4]}, "cape"))

    def test_portfolio_reconciliation(self):
        task = TASKS / "sails-charter-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        actions = json.loads((task / "solution/route.json").read_text())
        for action in actions:
            game.step(action)
        self.assertTrue(game.success())
        book = game.observe()["ledger"]
        self.assertEqual(len(book["profits"]), 5)
        self.assertEqual(sum(book["profits"].values()), game.observe()["cash"] - 2000)
        final = dict(metrics=game.metrics(), steps=len(actions), success=True,
                     terminated=True, truncated=False, **{"return": 1})
        validate_metrics(final, config)
        final["metrics"]["ledger"]["units"] += 1
        with self.assertRaises(ValueError):
            validate_metrics(final, config)
        final["metrics"] = game.metrics()
        final["metrics"]["orders"][0] = "sail0"
        with self.assertRaises(ValueError):
            validate_metrics(final, config)

    def test_survey_reveals_only_local_quotes(self):
        config = load(TASKS / "sails-cape-i01-standard")
        game = Adapter(config)
        self.addCleanup(game.close)
        quotes = {}
        for action in ("Cotton:99", "sail2", "sail0", "sail1", "sail5", "sail3",
                       "sail4", "Tools:99", "sail0"):
            view = game.observe()
            self.assertEqual(view["phase"], "survey")
            self.assertEqual((view["cash"], view["hold"]), (2000, {}))
            self.assertEqual([i for i, row in enumerate(view["ports"]) if row], [view["port"]])
            quotes[view["port"]] = view["ports"][view["port"]].copy()
            view["ports"][view["port"]].clear()
            self.assertTrue(game.observe()["ports"][view["port"]])
            game.step(action)
            partial = dict(metrics=game.metrics(), steps=game.steps, success=False,
                           terminated=False, truncated=False, **{"return": 0})
            validate_metrics(partial, config)
        view = game.observe()
        self.assertEqual(len(quotes), 6)
        self.assertEqual((view["phase"], view["survey_steps"], view["visited"]), ("trade", 9, [0]))
        self.assertEqual(view["ports"][0], quotes[0])
        self.assertTrue(all(row is None for row in view["ports"][1:]))
        game.step("Cotton:99")
        game.step("sail2")
        view = game.observe()
        self.assertEqual((view["survey_steps"], view["visited"]), (9, [0, 2]))
        self.assertEqual(view["ports"][2], quotes[2])
        self.assertIsNone(view["ports"][0])
        self.assertGreater(view["hold"]["Cotton"], 0)

    def test_reverse_survey_and_alternate_route(self):
        task = TASKS / "sails-cape-i01-standard"
        config = load(task)
        game = Adapter(config)
        self.addCleanup(game.close)
        for port in reversed(range(6)):
            game.step(f"sail{port}")
        for action in ("Cotton:99", "sail4", "Tools:99", "sail3", "Cotton:-99", "sail1",
                       "Tools:99", "sail2", "Tools:-99", "Wheat:99", "sail5"):
            game.step(action)
        self.assertTrue(game.success())
        self.assertEqual(game.observe()["cash"], 3442)
        final = dict(metrics=game.metrics(), steps=game.steps, success=True,
                     terminated=True, truncated=False, **{"return": 1})
        validate_metrics(final, config)
        for field, value in (("phase", "survey"), ("survey_steps", 5)):
            final["metrics"] = game.metrics()
            final["metrics"][field] = value
            with self.assertRaises(ValueError):
                validate_metrics(final, config)

    def test_introductory_markets_remain_visible(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        view = game.observe()
        self.assertNotIn("phase", view)
        self.assertTrue(all(view["ports"]))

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
