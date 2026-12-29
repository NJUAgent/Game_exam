"""Exercise the frozen adapter against Gymnasium in the native sim image."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "game_first_exam" / path)
                for path in ("benchmarks/gym-sailing", "runtime")]

from adapter import OBSERVATION_FIELDS, Adapter
from config_schema import register_instance_schema, validate_instance
from grade import grade
import gymnasium as gym
import instance_schema
from metric_rules import sailing_score, validate_metrics
import numpy as np
from server import Game, InvalidAction, digest

TASKS = ROOT / "game_first_exam/tasks/gym-sailing"
INSTANCES = {
    family: json.loads((TASKS / f"gym-sailing-{family}-i01-standard/tests/instance.json").read_text())
    for family in instance_schema.SCENARIOS
}
register_instance_schema(instance_schema)


class GymSailingTests(unittest.TestCase):
    def test_native_equivalence_and_read_only_frames(self):
        for family, instance in INSTANCES.items():
            with self.subTest(family=family):
                validate_instance(instance)
                adapter = Adapter(instance)
                native = gym.make(instance["env_id"])
                try:
                    seed = instance["seed"]
                    native.unwrapped.np_random = np.random.default_rng(seed)
                    random_state = np.random.get_state()
                    try:
                        np.random.seed(seed)
                        obs, _ = native.reset(seed=seed)
                    finally:
                        np.random.set_state(random_state)
                    initial = adapter.fingerprint()
                    self.assertEqual(initial, instance["initial_state_sha256"])
                    self.assertEqual(list(adapter.observe().values()), obs.tolist())
                    self.assertAlmostEqual(adapter.distance, instance_schema.START_DISTANCE[family], places=9)
                    self.assertEqual(adapter.metrics()["sailing_score"], 0)
                    rng = digest(adapter.env.unwrapped.np_random.bit_generator.state)
                    frame = adapter.frame()
                    self.assertEqual((frame.shape, frame.dtype), ((680, 680, 3), np.uint8))
                    np.testing.assert_array_equal(frame, adapter.frame())
                    self.assertEqual(adapter.fingerprint(), initial)
                    self.assertEqual(digest(adapter.env.unwrapped.np_random.bit_generator.state), rng)
                    self.assertEqual(tuple(adapter.observe()), OBSERVATION_FIELDS)
                    for command in ("1", "0", "-1", "0") * 30:
                        action = int(command) + 1 if adapter.discrete else np.array([float(command)])
                        obs, reward, terminated, truncated, info = native.step(action)
                        transition = adapter.step(command)
                        self.assertEqual(list(adapter.observe().values()), obs.tolist())
                        self.assertEqual(transition.reward, reward)
                        self.assertEqual(transition.terminated, terminated)
                        self.assertEqual(transition.truncated, truncated)
                        self.assertEqual(adapter.metrics()["distance_m"], info["distance2target"])
                finally:
                    native.close()
                    adapter.close()

    def test_invalid_action_and_public_limit(self):
        for family, invalid in (("beam-start", ("1.01", "nan")), ("discrete-tack", ("0.5", "2"))):
            instance = INSTANCES[family]
            with self.subTest(family=family), tempfile.TemporaryDirectory() as output:
                game = Game.open(Adapter, instance, None, output)
                try:
                    for action in invalid:
                        with self.assertRaises(InvalidAction):
                            game.submit({"action": action, "expected_step": 0, "request_id": action})
                    self.assertEqual(game.steps, 0)
                    # With a test-only one-step public budget the boat is still sailing.
                    game.max_steps = 1
                    game.submit({"action": "0", "expected_step": 0, "request_id": "valid"})
                    self.assertEqual(game.final["reason"], "step_limit")
                    self.assertFalse(game.final["terminated"] or game.final["truncated"])
                    self.assertFalse(game.final["success"])
                    validate_metrics(game.final, instance)
                    game.final["return"] += 1
                    with self.assertRaisesRegex(ValueError, "sailing return"):
                        validate_metrics(game.final, instance)
                finally:
                    game.close()

    def test_native_time_limit_and_course_exit(self):
        for seed, outcome in ((35, "native_time_limit"), (33, "course_exit")):
            adapter = Adapter({**INSTANCES["beam-start"], "seed": seed})
            try:
                reward = 0
                while True:
                    transition = adapter.step("0")
                    reward += transition.reward
                    if transition.terminated or transition.truncated:
                        break
                metrics = adapter.metrics()
                self.assertEqual(metrics["outcome"], outcome)
                if outcome == "course_exit":
                    self.assertEqual(metrics["sailing_score"], 0)
                validate_metrics({
                    "metrics": metrics, "return": reward, "terminated": transition.terminated,
                    "truncated": transition.truncated, "steps": adapter.steps, "success": False,
                }, INSTANCES["beam-start"])
            finally:
                adapter.close()

    def test_no_action_is_a_valid_failure(self):
        instance = INSTANCES["beam-start"]
        with tempfile.TemporaryDirectory() as output:
            game = Game.open(Adapter, instance, None, output)
            game.close()
            result = grade(game.final, instance, validate_metrics)
            self.assertEqual(result["primary_score"], 0)
            self.assertEqual(result["reason"], "agent_finished")

    def test_progress_scoring_and_verifier(self):
        instance = INSTANCES["beam-start"]
        start = instance_schema.START_DISTANCE[instance["family"]]
        radius = instance_schema.TARGET_RADIUS
        for distance, score in ((start + 1, 0), ((start + radius) / 2, 50),
                                (radius, 99.999999), (radius - 0.01, 100)):
            with self.subTest(distance=distance):
                won = distance < radius
                self.assertEqual(sailing_score(instance["family"], distance), score)
                final = {"steps": 40, "terminated": won, "truncated": False, "success": won,
                         "return": 10 * (start - distance) - 0.1 * (40 - won) + 100 * won,
                         "metrics": {"start_l8": start, "final_l8": distance, "distance_m": distance, "outcome": "target_reached" if won else "sailing",
                                     "success": int(won), "sailing_score": score}}
                validate_metrics(final, instance)
                final["metrics"]["sailing_score"] = score + 1
                with self.assertRaisesRegex(ValueError, "inconsistent sailing score"):
                    validate_metrics(final, instance)


if __name__ == "__main__":
    unittest.main()
