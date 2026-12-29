"""Exercise all frozen references using the pinned native engine."""
import json
from contextlib import ExitStack
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "benchmarks/tessel"), str(ROOT / "runtime")]
import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema
from grade import grade
from instance_schema import SETUPS
from metric_rules import validate_metrics
from server import Game, InvalidAction

register_instance_schema(instance_schema)

ORACLE_POINTS = {"square-regions": 228, "hexagon-regions": 303, "penrose-regions": 202}


class Tessel(unittest.TestCase):
    def test_frozen_reference_and_verification(self):
        for family, (_, _, _, initial) in SETUPS.items():
            task = ROOT / "tasks/tessel" / f"tessel-{family}-i01-standard"
            instance = json.loads((task / "tests/instance.json").read_text())
            with self.subTest(family=family), ExitStack() as cleanup:
                tmp = cleanup.enter_context(tempfile.TemporaryDirectory())
                cleanup.enter_context(
                    patch.dict(os.environ, TESSEL_REPLAY=str(Path(tmp) / "replay.html")))
                game = Game.open(Adapter, instance, None, tmp)
                cleanup.callback(game.close)
                start = game.observe()
                self.assertFalse(start["done"])
                self.assertEqual(start, {**game.observe(), "time_left_s": start["time_left_s"]})
                self.assertEqual(set(start["observation"]), {
                    "accepted", "points", "remaining_tiles", "sites", "slots", "tiles",
                })
                self.assertEqual(start["observation"]["remaining_tiles"], initial)
                self.assertEqual(len(start["observation"]["slots"]), 3)
                initial_hash = game.adapter.fingerprint()

                def submit(action):
                    return game.submit({"action": action, "expected_step": game.steps, "request_id": str(game.steps)})

                self.assertFalse(submit("PLACE 0 9999 0")["observation"]["accepted"])
                self.assertEqual(game.adapter.fingerprint(), initial_hash)
                solution = (task / "solution/actions.txt").read_text().splitlines()
                for action in solution:
                    obs = submit(action)
                    self.assertTrue(obs["observation"]["accepted"], action)
                self.assertTrue(obs["done"])
                self.assertEqual(game.final["reason"], "native_terminated")
                points = obs["observation"]["points"]
                self.assertEqual(points, ORACLE_POINTS[family])
                result = grade(game.final, instance, validate_metrics)
                self.assertEqual(result["primary_score"], points)
                self.assertEqual(result["success"], 1)
                game.final["metrics"]["native_points"] += 1
                with self.assertRaises(ValueError):
                    validate_metrics(game.final, instance)
                game.final["return"] += 1
                with self.assertRaisesRegex(ValueError, "replay differs"):
                    validate_metrics(game.final, instance)
                replay = (Path(tmp) / "replay.html").read_text()
                self.assertIn(json.dumps(["PLACE 0 9999 0", *solution]), replay)
                self.assertNotIn("__VIEWER__", replay)

    def test_cycle_changes_rack_but_noop_gets_zero(self):
        family = next(iter(SETUPS))
        task = ROOT / "tasks/tessel" / f"tessel-{family}-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            game = Game.open(Adapter, instance, None, tmp)
            try:
                start = game.observe()["observation"]
                after = game.submit({"action": "CYCLE", "expected_step": 0, "request_id": "cycle"})["observation"]
                self.assertTrue(after["accepted"])
                self.assertNotEqual(after["slots"], start["slots"])
                self.assertEqual(after["tiles"], start["tiles"])
                self.assertEqual(after["remaining_tiles"], start["remaining_tiles"])
                game.finalize("agent_finished")
                self.assertEqual(game.final["metrics"]["native_points"], 0)
                self.assertFalse(game.final["success"])
                validate_metrics(game.final, instance)
            finally:
                game.close()

    def test_early_stop_preserves_native_partial_score(self):
        family = "square-regions"
        task = ROOT / "tasks/tessel/tessel-square-regions-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            game = Game.open(Adapter, instance, None, tmp)
            try:
                response = game.submit({"action": "PLACE 0 0 0", "expected_step": 0, "request_id": "first"})
                self.assertFalse(response["done"])
                self.assertEqual(response["observation"]["points"], 2)
                game.finalize("agent_finished")
                result = grade(game.final, instance, validate_metrics)
                self.assertEqual(result["primary_score"], 2)
                self.assertEqual(result["success"], 0)
            finally:
                game.close()

    def test_format_errors_and_public_command_limit(self):
        task = ROOT / "tasks/tessel/tessel-hexagon-regions-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            game = Game.open(Adapter, instance, None, tmp)
            try:
                with self.assertRaises(InvalidAction):
                    game.submit({"action": "PLACE 3 0 0", "expected_step": 0, "request_id": "bad"})
                self.assertEqual(game.steps, 0)
                for step in range(instance["max_steps"]):
                    response = game.submit({"action": "PLACE 0 9999 0", "expected_step": step,
                                            "request_id": str(step)})
                    self.assertFalse(response["observation"]["accepted"])
                self.assertTrue(response["done"])
                self.assertEqual(game.final["reason"], "step_limit")
                self.assertFalse(game.final["terminated"])
                self.assertEqual(grade(game.final, instance, validate_metrics)["primary_score"], 0)
            finally:
                game.close()


if __name__ == "__main__":
    unittest.main()
