"""Exercise all frozen tasks with ALE's unwrapped Gymnasium environment."""
import base64
import importlib.util
import io
import json
import random
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import gymnasium
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GAMES = ROOT / "game_first_exam"
sys.path[:0] = [str(ROOT / "scripts"), str(GAMES / "runtime"), str(GAMES / "benchmarks/ale")]
from ale_metrics import validate_metrics
from config_schema import validate_instance, validate_spec
from contracts import Transition
from game_schemas import register_schemas
from grade import grade
from server import Game, InvalidAction


def load_adapter(benchmark):
    spec = importlib.util.spec_from_file_location(benchmark, GAMES / "benchmarks" / benchmark / "adapter.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Adapter


class ArcadeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_schemas()

    def test_frozen_reference_matches_native_episode(self):
        for benchmark in ("breakout", "qbert", "seaquest"):
            adapter = load_adapter(benchmark)
            for task in sorted((GAMES / "tasks" / benchmark).glob("*-standard")):
                with self.subTest(task=task.name):
                    instance = validate_instance(json.loads((task / "tests/instance.json").read_text()))
                    for changed in ({"seed": instance["seed"] + 1},
                                    {"opening": [] if instance["opening"] else [[1, "NOOP"]]},
                                    {"initial_state_sha256": "0" * 64},
                                    {"evaluation": "best-of-three/1.0"}):
                        with self.assertRaises(ValueError):
                            validate_instance({**instance, **changed})
                    native = gymnasium.make("ale_py:" + instance["env_id"], mode=instance["mode"],
                                            difficulty=instance["difficulty"])
                    self.addCleanup(native.close)
                    pixels, info = native.reset(seed=instance["seed"])
                    actions = native.unwrapped.get_action_meanings()
                    for count, action in instance["opening"]:
                        for _ in range(count):
                            pixels, _, terminated, truncated, info = native.step(actions.index(action))
                            self.assertFalse(terminated or truncated)
                    actual = adapter(instance)
                    self.addCleanup(actual.close)
                    spec = validate_spec(actual.spec(), instance)
                    self.assertEqual(spec["action_schema"]["enum"], actions)
                    initial = actual.fingerprint()
                    self.assertEqual(initial, instance["initial_state_sha256"])
                    observed = actual.observe()
                    public_fields = {"image_png_base64", "lives", "reward", "native_return"}
                    if benchmark == "seaquest":
                        public_fields.add("refill_completed")
                        self.assertFalse(observed["refill_completed"])
                    self.assertEqual(set(observed), public_fields)
                    self.assertEqual(observed["reward"], 0)
                    self.assertEqual(observed["native_return"], 0)
                    self.assertEqual(observed["lives"], info["lives"])
                    image = Image.open(io.BytesIO(base64.b64decode(observed["image_png_base64"])))
                    self.assertEqual(image.size, (160, 210))
                    np.testing.assert_array_equal(np.asarray(image), pixels)
                    self.assertEqual(actual.observe(), observed)
                    self.assertEqual(actual.fingerprint(), initial)

                    reference = json.loads((task / "solution/actions.json").read_text())
                    self.assertTrue(reference)
                    self.assertLessEqual(len(reference), instance["max_steps"])
                    rng = random.Random(11)
                    total = 0
                    for step, action in enumerate(reference, 1):
                        pixels, reward, terminated, truncated, info = native.step(actions.index(action))
                        self.assertEqual(actual.step(action), Transition(reward, terminated, truncated))
                        np.testing.assert_array_equal(actual.frame(), pixels)
                        total += reward
                        self.assertEqual(actual.metrics()["native_return"], total)
                        self.assertEqual(actual.metrics()["lives"], info["lives"])
                        if step == 1:
                            json.dumps(actual.observe())
                        if terminated or truncated:
                            self.assertEqual(step, len(reference))
                    oracle = tomllib.loads((task / "task.toml").read_text())["metadata"]["oracle"]
                    self.assertEqual(actual.success(), total >= instance["target"])
                    self.assertEqual(actual.success(), oracle == "full")
                    self.assertEqual(actual.metrics()["normalized_score"], 100)
                    self.assertEqual(actual.metrics()["target_fraction"], 1)
                    if benchmark == "seaquest" and instance["opening"]:
                        self.assertTrue(actual.metrics()["refill_completed"])
                        self.assertIs(type(actual.metrics()["refill_completed"]), bool)

                    for _ in range(10):
                        action = rng.choice(actions)
                        if terminated or truncated:
                            break
                        pixels, reward, terminated, truncated, _ = native.step(actions.index(action))
                        self.assertEqual(actual.step(action), Transition(reward, terminated, truncated))
                        np.testing.assert_array_equal(actual.frame(), pixels)

    def test_public_budget_and_grader(self):
        task = GAMES / "tasks/breakout/breakout-volley-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        adapter = load_adapter("breakout")
        with tempfile.TemporaryDirectory() as folder:
            game = Game.open(adapter, instance, task / "environment/sim", folder)
            self.addCleanup(game.close)
            with self.assertRaises(InvalidAction):
                game.submit({"action": "RESET", "expected_step": 0, "request_id": "bad"})
            self.assertEqual(game.observe()["step"], 0)
            reply = game.submit({"action": "NOOP", "expected_step": 0, "request_id": "good"})
            self.assertEqual(reply["steps_remaining"], instance["max_steps"] - 1)
            self.assertFalse(reply["done"])
            game.finalize("agent_finished")
            final = json.loads((Path(folder) / "final.json").read_text())
            self.assertEqual(grade(final, instance, validate_metrics)["primary_score"], 0)
            self.assertFalse(final["truncated"])
            final["metrics"]["normalized_score"] = 100
            with self.assertRaisesRegex(ValueError, "normalized score"):
                grade(final, instance, validate_metrics)
            final["metrics"]["target_fraction"] = 1
            with self.assertRaisesRegex(ValueError, "target fraction"):
                grade(final, instance, validate_metrics)

    def test_native_truncation_is_preserved(self):
        task = GAMES / "tasks/breakout/breakout-volley-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        actual = load_adapter("breakout")(instance)
        self.addCleanup(actual.close)
        # The same ALE wrapper with a shorter native cap makes the boundary test cheap.
        actual.env.close()
        actual.env = gymnasium.make("ale_py:" + instance["env_id"], max_num_frames_per_episode=4)
        actual.image, actual.info = actual.env.reset(seed=instance["seed"])
        self.assertEqual(actual.step("NOOP"), Transition(0, False, True))

    def test_seaquest_refill_after_losing_a_submarine_does_not_count(self):
        task = GAMES / "tasks/seaquest/seaquest-rescue-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        actual = load_adapter("seaquest")(instance)
        self.addCleanup(actual.close)
        first_lives = actual.info["lives"]
        for _ in range(180):
            actual.step("NOOP")
            if actual.info["lives"] < first_lives:
                break
        self.assertLess(actual.info["lives"], first_lives)
        for _ in range(50):
            actual.step("UP")
        self.assertFalse(actual.metrics()["refill_completed"])
        self.assertEqual(actual.metrics()["target_fraction"], 0)

    def test_public_limit_is_not_native_truncation(self):
        task = GAMES / "tasks/breakout/breakout-volley-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            game = Game.open(load_adapter("breakout"), instance, task / "environment/sim", folder)
            self.addCleanup(game.close)
            with patch.object(game.recorder, "frame"):
                for count in range(instance["max_steps"]):
                    reply = game.submit({"action": "NOOP", "expected_step": count, "request_id": str(count)})
            self.assertTrue(reply["done"])
            self.assertEqual(game.final["reason"], "step_limit")
            self.assertFalse(game.final["terminated"])
            self.assertFalse(game.final["truncated"])


if __name__ == "__main__":
    unittest.main()
