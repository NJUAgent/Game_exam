"""Exercise native puzzle input, visible observations and the trusted grader."""
import json
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = sys.argv.pop(1)
GAMES = ROOT / "game_first_exam"
ENGINE = GAMES / "benchmarks/rlp"
sys.path[:0] = [str(GAMES / "benchmarks" / BENCHMARK), str(ENGINE), str(GAMES / "runtime")]

from adapter import Adapter
import instance_schema
from config_schema import register_instance_schema, validate_instance
from grade import grade
from metric_rules import validate_metrics
from server import Game, InvalidAction

register_instance_schema(instance_schema)


class PuzzleTests(unittest.TestCase):
    def test_reject_profile_drift(self):
        for task in (GAMES / "tasks" / BENCHMARK).glob("*-standard"):
            instance = json.loads((task / "tests/instance.json").read_text())
            for change in ({"max_steps": None}, {"max_steps": 1}, {"seed": 0},
                           {"capabilities": dict(instance["capabilities"], images=False)},
                           {"metric_spec": dict(instance["metric_spec"], primary="success")},
                           {"interaction": "frozen"}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    validate_instance({**instance, **change})

    def test_frozen_reference_and_nop(self):
        tasks = sorted((GAMES / "tasks" / BENCHMARK).glob("*-standard"))
        self.assertEqual(len(tasks), 3)
        for task in tasks:
            instance = json.loads((task / "tests/instance.json").read_text())
            actions = json.loads((task / "solution/actions.json").read_text())
            for solve in (False, True):
                with self.subTest(task=task.name, solve=solve), tempfile.TemporaryDirectory() as tmp, ExitStack() as cleanup:
                    game = Game.open(Adapter, instance, task, tmp)
                    cleanup.callback(game.close)
                    self.assertIsNone(game.final)
                    first = game.observe()["observation"]
                    self.assertEqual(first, game.adapter.observe())
                    self.assertEqual(game.adapter.fingerprint(), instance["initial_state_sha256"])
                    self.assertEqual(game.adapter.frame().shape, (512, 512, 3))
                    with self.assertRaises(InvalidAction):
                        game.submit({"action": "solve", "expected_step": 0, "request_id": "illegal"})
                    if BENCHMARK == "blackbox":
                        self.assertEqual(first["ports"], [None] * (2 * (first["width"] + first["height"])))
                        self.assertEqual(first["marks"], [])
                        self.assertEqual(set(first), {"ports", "marks", "width", "height", "ball_range",
                                                      "check_feedback", "native_status", "image_png_base64"})
                        if solve:
                            empty = game.submit({"action": "check", "expected_step": 0, "request_id": "check"})
                            self.assertEqual(empty["steps_remaining"], instance["max_steps"] - 1)
                            self.assertEqual(game.adapter.fingerprint(), instance["initial_state_sha256"])
                            obs = game.submit({"action": "probe 0", "expected_step": 1, "request_id": "probe"})
                            self.assertIsNotNone(obs["observation"]["ports"][0])
                    if solve:
                        for action in actions:
                            response = game.submit({"action": action, "expected_step": game.steps,
                                                    "request_id": str(game.steps)})
                        self.assertTrue(response["done"])
                    else:
                        game.finalize("agent_finished")
                    result = grade(game.final, instance, validate_metrics)
                    self.assertEqual(result["primary_score"], 100 * int(solve))
                    self.assertEqual(result["success"], int(solve))
                    self.assertEqual(result["return"], 100 * int(solve))
                    game.final["metrics"]["normalized_score"] = 100 * int(not solve)
                    with self.assertRaisesRegex(ValueError, "normalized score"):
                        grade(game.final, instance, validate_metrics)


if __name__ == "__main__":
    unittest.main()
