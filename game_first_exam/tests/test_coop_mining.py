"""Compare the frozen references with Melting Pot's original scenarios."""
from contextlib import closing
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from meltingpot.python import scenario

GAMES = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GAMES / "benchmarks/coop-mining"), str(GAMES / "runtime")]
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance, validate_spec
from contracts import Transition
from grade import grade
import instance_schema
from instance_schema import ACTIONS, SCENARIOS
from metric_rules import validate_metrics
from server import Game


class MiningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_instance_schema(instance_schema)

    def test_native_references(self):
        for family, (native_id, _, target, _) in SCENARIOS.items():
            with self.subTest(family=family):
                task, = (GAMES / "tasks/coop-mining").glob(f"coop-mining-{family}-i*-standard")
                instance = validate_instance(json.loads((task / "tests/instance.json").read_bytes()))
                actions = json.loads((task / "solution/actions.json").read_bytes())
                length = len(actions)
                self.assertEqual(length, instance["max_steps"])
                with closing(Adapter(instance)) as adapter:
                    validate_spec(adapter.spec(), instance)
                    initial = adapter.fingerprint()
                    self.assertEqual(initial, instance["initial_state_sha256"])
                    observed = adapter.observe()
                    self.assertEqual(adapter.frame().shape, (216, 216, 3))
                    self.assertEqual(adapter.rgb.shape, (88, 88, 3))
                    self.assertEqual(set(observed), {"image_png_base64", "ready_to_mine", "reward", "native_return"})
                    self.assertEqual(adapter.observe(), observed)
                    self.assertEqual(adapter.fingerprint(), initial)
                    with self.assertRaises(ValueError):
                        adapter.step("illegal")
                    self.assertEqual(adapter.fingerprint(), initial)
                    random.seed(instance["seed"])
                    with scenario.build(native_id) as env:
                        native = env.reset()
                        total = 0.0
                        for step, action in enumerate(actions, 1):
                            native = env.step([ACTIONS.index(action)])
                            reward = float(native.reward[0])
                            ended = native.last()
                            self.assertEqual(adapter.step(action), Transition(
                                reward, bool(ended and native.discount == 0), bool(ended and native.discount != 0)))
                            np.testing.assert_array_equal(adapter.rgb, native.observation[0]["RGB"])
                            self.assertEqual(adapter.ready, float(native.observation[0]["READY_TO_SHOOT"]))
                            total += reward
                            self.assertEqual(adapter.total, total)
                            self.assertEqual(adapter.metrics()["normalized_score"], 100 * min(1, total / target))
                            if ended:
                                self.assertEqual(step, length)
                    self.assertEqual(total, instance["target"])
                    evidence = {"metrics": adapter.metrics(), "return": total, "success": True, "steps": length,
                                "terminated": bool(ended and native.discount == 0),
                                "truncated": bool(ended and native.discount != 0)}
                    validate_metrics(evidence, instance)
                    self.assertTrue(adapter.success())
                    with self.assertRaises(ValueError):
                        validate_metrics({**evidence, "return": total + 1}, instance)

    def test_partial_credit_and_corrupt_evidence(self):
        task, = (GAMES / "tasks/coop-mining").glob("coop-mining-iron-competition-*")
        instance = validate_instance(json.loads((task / "tests/instance.json").read_bytes()))
        for iron, gold in ((0, 0), (1, 2), (4, 4)):
            score = iron + 8 * gold
            fraction = min(1.0, score / 35)
            metrics = dict(native_return=score, iron=iron, gold=gold, target_fraction=fraction,
                           normalized_score=100 * fraction)
            final = {"metrics": metrics, "steps": 30, "success": score >= 35, "terminated": False,
                     "truncated": False, "return": score}
            validate_metrics(final, instance)
            for field in metrics:
                with self.subTest(field=field, score=score), self.assertRaises(ValueError):
                    validate_metrics({**final, "metrics": {**metrics, field: metrics[field] + 1}}, instance)
            for change in ({"success": not final["success"]}, {"terminated": True}, {"truncated": True}):
                with self.assertRaises(ValueError):
                    validate_metrics({**final, **change}, instance)
        with self.assertRaises(ValueError):
            validate_metrics({**final, "steps": 10}, instance)

    def test_timeout_preserves_earned_points_and_sealed_record(self):
        task, = (GAMES / "tasks/coop-mining").glob("coop-mining-cooperators-*")
        instance = json.loads((task / "tests/instance.json").read_bytes())
        with tempfile.TemporaryDirectory() as tmp, closing(Game(Adapter(instance), instance, tmp, 3600)) as game:
            game.spec()
            self.assertIsNone(game.started)
            obs = game.observe()
            self.assertIsNotNone(game.started)
            for action in json.loads((task / "solution/actions.json").read_bytes()):
                obs = game.submit({"action": action, "expected_step": obs["step"], "request_id": str(obs["step"])})
                if obs["observation"]["reward"]:
                    break
            game.started -= 3600
            self.assertTrue(game.observe()["done"])
            final = json.loads((Path(tmp) / "final.json").read_bytes())
            events = [json.loads(line) for line in (Path(tmp) / "episode.jsonl").read_text().splitlines()]
            self.assertEqual(events[-1], {"event": "final", **final})
            self.assertEqual(sum(step["reward"] for step in events[1:-1]), final["return"])
            self.assertEqual(final["reason"], "time_limit")
            result = grade(final, instance, validate_metrics)
            self.assertGreater(result["primary_score"], 0)
            self.assertLess(result["primary_score"], 100)
            self.assertFalse(result["success"])
            self.assertEqual(result["primary_score"], 100 * (obs["observation"]["native_return"] / 348))


if __name__ == "__main__":
    unittest.main()
