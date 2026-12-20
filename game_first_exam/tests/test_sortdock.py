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
TASKS = EXAM / "tasks/sortdock"
sys.path[:0] = [str(EXAM / "benchmarks/sortdock"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "sortdock-inbound-i01-standard"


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

    def test_orders(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        game.observe()["orders"].clear()
        self.assertEqual(len(game.observe()["orders"]), 4)
        game.step("pick0")
        self.assertEqual(game.observe()["held"], game.observe()["parcels"][0])
        game.step("pick0")
        self.assertIsNone(game.observe()["held"])
        self.assertEqual(game.observe()["seconds"], 118)

    def test_native_sequence_stays_strict(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        self.assertNotIn("manifest", game.observe())
        for action in ("rack1", "pick1", "italy"):
            game.step(action)
        view = game.observe()
        self.assertEqual(view["held"], view["orders"][1])
        self.assertEqual((view["done"], view["score"]), (0, -10))

    def scheduled(self, family, survey=True):
        game = Adapter(load(TASKS / f"sortdock-{family}-i01-standard"))
        self.addCleanup(game.close)
        if survey and game.observe().get("phase") == "survey":
            for rack in (1, 2, 3, 4, 5, 0):
                game.step(f"rack{rack}")
        return game

    def test_scheduling_preserves_order_on_rejection(self):
        game = self.scheduled("queue")
        view = game.observe()
        view["manifest"].clear()
        self.assertEqual(len(game.observe()["manifest"]), 12)
        for action in ("rack3", "pick0", "france"):
            game.step(action)
        self.assertEqual(game.observe()["held"], view["orders"][2])
        self.assertEqual(game.observe()["orders"], view["orders"])
        self.assertEqual(game.observe()["score"], -10)
        game.step("italy")
        state = game.observe()
        self.assertEqual(state["orders"][:3], view["orders"][:2] + view["orders"][3:])
        self.assertEqual(state["orders"][3], state["manifest"][4][0])
        self.assertEqual(state["deliveries"], [[2, 4]])
        self.assertEqual(state["score"], 10)

    def test_fifth_order_is_not_available(self):
        game = self.scheduled("queue")
        view = game.observe()
        label, rack, slot, _, _ = view["manifest"][4]
        for action in (f"rack{rack}", f"pick{slot}", "italy"):
            game.step(action)
        self.assertEqual(game.observe()["held"], label)
        self.assertEqual(game.observe()["orders"], view["orders"])
        self.assertEqual(game.observe()["score"], -10)

    def test_perfect_fifo_score_can_exceed_rack_limit(self):
        game = self.scheduled("queue")
        docks = {"f": "france", "g": "germany", "i": "italy"}
        for row, country in zip(game.observe()["manifest"], "ifififfgfgfg"):
            label, rack, slot, _, _ = row
            if game.observe()["rack"] != rack:
                game.step(f"rack{rack}")
            game.step(f"pick{slot}")
            self.assertEqual(game.observe()["held"], label)
            result = game.step(docks[country])
        self.assertTrue(result.terminated)
        self.assertEqual(game.metrics()["score"], 240)
        self.assertEqual(game.observe()["violation"], "rack limit")
        self.assertFalse(game.success())

    def test_timing_contracts(self):
        cases = [
            ("customs", 7, ["rack3", "pick3", "italy"], None),
            ("customs", 8, ["rack3", "pick3", "italy"], "departure window"),
            ("freight", 0, ["rack3", "pick5", "germany", "rack2", "pick1", "germany"], "dock spacing"),
            ("freight", 0, ["rack3", "pick5", "germany", "rack2", "rack2", "pick1", "germany"], None),
            ("airbridge", 8, ["rack1", "pick2", "germany"], None),
            ("airbridge", 9, ["rack1", "pick2", "germany"], "dock closed"),
        ]
        for family, wait, actions, expected in cases:
            with self.subTest(family=family, wait=wait, violation=expected):
                game = self.scheduled(family)
                for action in ["rack0"] * wait + actions:
                    game.step(action)
                self.assertEqual(game.observe()["violation"], expected)
                self.assertEqual(game.metrics()["switches"], 2 if family == "freight" else 1)

    def schedule_evidence(self, game):
        return {"steps": game.steps, "metrics": game.metrics(), "success": game.success(),
                "return": int(game.success()), "terminated": game.finished(), "truncated": False}

    def test_change_rack_with_parcel_in_hand(self):
        config = load(TASKS / "sortdock-queue-i01-standard")
        game = self.scheduled("queue")
        for action in ("rack1", "pick0", "rack2", "italy", "pick5", "france"):
            game.step(action)
            validate_metrics(self.schedule_evidence(game), config)
        self.assertEqual(game.metrics()["deliveries"], [[0, 4], [1, 6]])
        self.assertEqual(game.metrics()["switches"], 2)

        # With one fewer action before dispatch, the second rack cannot
        # have been reached in time. Later spare actions cannot fix it.
        for log in ([[0, 3], [1, 5]], [[0, 4], [1, 5]], [[0, 2], [1, 6]]):
            bad = self.schedule_evidence(game)
            bad["metrics"]["deliveries"] = log
            with self.assertRaises(ValueError):
                validate_metrics(bad, config)
        bad = self.schedule_evidence(game)
        bad["metrics"]["switches"] = 1
        with self.assertRaises(ValueError):
            validate_metrics(bad, config)

    def test_detours_waits_and_wrong_dock_costs(self):
        config = load(TASKS / "sortdock-queue-i01-standard")
        game = self.scheduled("queue")
        for action in ("rack1", "pick0", "france", "rack3", "rack2", "italy",
                       "pick5", "france", "rack3", "pick0", "germany", "germany"):
            game.step(action)
            validate_metrics(self.schedule_evidence(game), config)
        self.assertEqual(game.metrics()["score"], 10)
        self.assertEqual(game.metrics()["deliveries"], [[0, 6], [1, 8]])
        bad = self.schedule_evidence(game)
        # Another wrong dock click would use the only action available
        # to pick a parcel after the second dispatch.
        bad["metrics"]["score"] -= 10
        with self.assertRaises(ValueError):
            validate_metrics(bad, config)

    def test_wrong_dock_requires_a_pick(self):
        config = load(TASKS / "sortdock-queue-i01-standard")
        game = self.scheduled("queue")
        game.step("rack0")
        game.step("rack1")
        validate_metrics(self.schedule_evidence(game), config)
        bad = self.schedule_evidence(game)
        bad["metrics"]["score"] = -10
        with self.assertRaises(ValueError):
            validate_metrics(bad, config)
        game.step("pick0")
        game.step("france")
        validate_metrics(self.schedule_evidence(game), config)
        self.assertEqual(game.metrics()["score"], -10)

    def test_survey_hides_orders_and_pauses_dispatch(self):
        config = load(TASKS / "sortdock-customs-i01-standard")
        game = self.scheduled("customs", survey=False)
        locations = {}
        for action in ("pick0", "italy", "rack3", "rack0", "rack1", "rack4", "rack5", "rack2", "rack0"):
            view = game.observe()
            self.assertEqual(view["phase"], "survey")
            self.assertEqual(view["orders"], [])
            self.assertNotIn("manifest", view)
            self.assertIsNone(view["held"])
            for index, label in enumerate(view["parcels"]):
                locations[label] = (view["rack"], index)
            game.step(action)
            validate_metrics(self.schedule_evidence(game), config)
        view = game.observe()
        self.assertEqual(view["phase"], "dispatch")
        self.assertEqual(view["inspected"], list(range(6)))
        self.assertEqual((view["seconds"], view["dispatch_step"], view["switches"]), (120, 0, 0))
        self.assertEqual(len(locations), 36)
        self.assertEqual(len(view["manifest"]), 16)
        for label, first, last in view["manifest"]:
            self.assertIn(label, locations)
            self.assertLessEqual(first, last)
        rack, slot = locations[view["orders"][0]]
        for action in (f"rack{rack}", f"pick{slot}", "italy"):
            game.step(action)
        self.assertEqual(game.metrics()["deliveries"], [[0, 3]])
        validate_metrics(self.schedule_evidence(game), config)
        for index in (-1, 2):
            bad = self.schedule_evidence(game)
            bad["metrics"]["survey"][index] = "rack0" if index == 2 else "rack1"
            with self.assertRaises(ValueError):
                validate_metrics(bad, config)

    def test_survey_and_carrying_across_racks(self):
        config = load(TASKS / "sortdock-freight-i01-standard")
        game = self.scheduled("freight")
        for action in ("rack3", "pick5", "rack2", "germany", "pick3", "france"):
            game.step(action)
            validate_metrics(self.schedule_evidence(game), config)
        self.assertEqual(game.metrics()["deliveries"], [[1, 4], [0, 6]])
        self.assertEqual(game.observe()["dispatch_step"], 6)
        self.assertEqual(game.steps, 12)
        self.assertIsNone(game.observe()["violation"])

    def test_source_rack_streak_ignores_movement(self):
        game = self.scheduled("airbridge")
        for action in ("rack1", "pick5", "italy", "pick2", "germany", "rack2", "rack1", "pick4"):
            game.step(action)
            self.assertIsNone(game.observe()["violation"])
        game.step("france")
        self.assertEqual(game.metrics()["score"], 60)
        self.assertEqual(game.observe()["violation"], "rack streak")

    def test_ordered_cleanup_interval(self):
        for waits, expected in ((1, "dock cleanup"), (2, None)):
            game = self.scheduled("lastcall")
            for action in ["rack1", "pick2", "france"] + ["rack1"] * waits + ["pick5", "germany"]:
                game.step(action)
            self.assertEqual(game.metrics()["score"], 40)
            self.assertEqual(game.observe()["violation"], expected)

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
        cases.append((CONTROL, EXAM / "tests/benchmarks/sortdock/loss.py", 0))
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
