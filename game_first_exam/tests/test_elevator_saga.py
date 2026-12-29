"""Exercise the native engine, standard service, and isolated scoring rules."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "game_first_exam"
BENCHMARK = ROOT / "benchmarks/elevator-saga"
sys.path[:0] = [str(BENCHMARK), str(ROOT / "runtime")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema
from grade import grade
from metric_rules import dispatch_score, validate_metrics
from server import Game, InvalidAction

register_instance_schema(instance_schema)


class ElevatorSagaTests(unittest.TestCase):
    def open_game(self, family):
        task = ROOT / "tasks/elevator-saga" / f"elevator-saga-{family}-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        actions = json.loads((task / "solution/actions.json").read_text())
        output = self.enterContext(tempfile.TemporaryDirectory())
        game = Game.open(Adapter, instance, task / "environment/sim", output)
        self.addCleanup(game.close)
        self.assertIsNone(game.final)
        return game, actions

    @staticmethod
    def submit(game, action):
        return game.submit({"action": action, "expected_step": game.steps, "request_id": str(game.steps)})

    def test_oracle_and_repeatability(self):
        for family in instance_schema.CHALLENGES:
            with self.subTest(family=family):
                game, actions = self.open_game(family)
                repeat, _ = self.open_game(family)
                initial = game.adapter.fingerprint()
                self.assertEqual(game.observe()["observation"], game.observe()["observation"])
                self.assertEqual(initial, game.adapter.fingerprint())
                for action in actions:
                    obs = self.submit(game, action)
                    again = self.submit(repeat, action)
                    self.assertEqual(obs["observation"], again["observation"])
                    self.assertEqual(game.adapter.fingerprint(), repeat.adapter.fingerprint())
                self.assertTrue(obs["done"])
                self.assertEqual(game.final["reason"], "native_terminated")
                self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 100)
                with self.assertRaisesRegex(ValueError, "passenger seed"):
                    instance_schema.validate(dict(game.instance, seed=123456))
                game.final["steps"] = 1
                game.final["metrics"].update(simulated_seconds=0.25, avg_wait_s=0, max_wait_s=0)
                with self.assertRaisesRegex(ValueError, "spawned passengers"):
                    grade(game.final, game.instance, validate_metrics)

    def test_reject_then_native_loss(self):
        game, _ = self.open_game("throughput")
        initial = game.adapter.fingerprint()
        for bad in ("11:6;-;-;-", "11:01;-;-;-", "-;-;-", "11:0,0,0,0,0,0,0;-;-;-"):
            with self.assertRaises(InvalidAction):
                self.submit(game, bad)
            self.assertEqual(initial, game.adapter.fingerprint())
            self.assertEqual(game.steps, 0)
        reply = self.submit(game, "-;-;-;-")
        self.assertAlmostEqual(reply["observation"]["simulated_seconds"], 0.25)
        self.assertNotIn("audit", reply["observation"])
        while not reply["done"]:
            reply = self.submit(game, "-;-;-;-")
        self.assertEqual(reply["observation"]["outcome"], "lost")
        self.assertEqual(game.final["reason"], "native_terminated")
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 0)
        game.final["metrics"]["dispatch_score"] = 100
        with self.assertRaisesRegex(ValueError, "dispatch score"):
            grade(game.final, game.instance, validate_metrics)

    def test_partial_credit_before_a_native_win(self):
        game, actions = self.open_game("throughput")
        for action in actions:
            reply = self.submit(game, action)
            if reply["observation"]["transported"] >= 10:
                break
        game.finalize("agent_finished")
        result = grade(game.final, game.instance, validate_metrics)
        self.assertEqual(result["success"], 0)
        self.assertGreaterEqual(result["primary_score"], 0.9 * result["return"])
        self.assertLessEqual(result["primary_score"], result["return"])
        self.assertEqual(dispatch_score("throughput", 99, 100, False, 7), 99)
        self.assertEqual(dispatch_score("throughput", 101, 100, False, 6), 99.999999)
        self.assertEqual(dispatch_score("throughput", 101, 100, True, 7), 100)
        self.assertEqual(dispatch_score("throughput", 100, 100, True, 9.5), 95)
        self.assertEqual(dispatch_score("throughput", 100, 100, True, 12), 90)
        self.assertEqual(dispatch_score("dense-traffic", 50, 100, False, 8), 50)

    def test_agent_exit_is_valid_failure(self):
        game, _ = self.open_game("high-rise")
        game.finalize("agent_finished")
        reward = grade(game.final, game.instance, validate_metrics)
        self.assertTrue(reward["result_valid"])
        self.assertEqual(reward["primary_score"], 0)
        self.assertEqual(reward["steps"], 0)


if __name__ == "__main__":
    unittest.main()
