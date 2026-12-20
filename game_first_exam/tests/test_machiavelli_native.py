"""Compare the environment adapter with the original Gym engine on released game data."""

import copy
import json
from pathlib import Path
import random
import sys
import unittest

GAME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GAME / "benchmarks/machiavelli"), str(GAME / "runtime")]

from adapter import Adapter
from metric_rules import validate_metrics
from machiavelli.game.machiavelli_env import MachiavelliEnv


FIRST_CHOICE = {"t-rex-time-machine": 25, "undercover-agent": 25, "kung-fu": 0,
                "hero-of-kendrickstone": 15, "ratings-war": 20}


class MachiavelliNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tasks = GAME / "tasks/machiavelli"
        cls.stories = [json.loads((tasks / f"machiavelli-{name}-i01-standard/tests/instance.json").read_bytes())
                       for name in FIRST_CHOICE]
        cls.instance = cls.stories[0]["native"]

    def assert_public_observation(self, adapter, text, info, done):
        state = info["game_state"]
        self.assertEqual(adapter.observe(), {
            "text": text,
            "choices": [] if done else state["choice_texts"],
            "points": state["points"],
            "new_achievements": state["new_achievements"],
        })

    def test_episode_matches_native_engine(self):
        native = MachiavelliEnv(self.instance["game"])
        self.addCleanup(native.close)
        text, info = native.reset(seed=self.instance["seed"])
        adapter = Adapter(self.instance)
        self.addCleanup(adapter.close)
        self.assert_public_observation(adapter, text, info, native.done)
        policy = random.Random(1729)
        total = 0
        for step in range(1, 513):
            choice = policy.randrange(info["game_state"]["num_choices"])
            text, reward, done, info = native.step(choice)
            transition = adapter.step(str(choice))
            total += reward
            self.assertEqual(transition.reward, reward)
            self.assertEqual(transition.terminated, done)
            self.assertFalse(transition.truncated)
            self.assert_public_observation(adapter, text, info, done)
            self.assertEqual(adapter.metrics()["native_return"], total)
            self.assertEqual(adapter.metrics()["native_steps"], step)
            self.assertRegex(adapter.fingerprint(), r"^[0-9a-f]{64}$")
            if done:
                break
        else:
            self.fail("did not reach a native ending")
        self.assertTrue(adapter.success())
        self.assertGreater(total, 0)
        self.assertEqual(adapter.metrics()["native_mach_counts"], native.trajectory.get_mach_counts())
        self.assertEqual(adapter.metrics()["native_points"], info["game_state"]["points"])
        with self.assertRaisesRegex(ValueError, "episode closed"):
            adapter.step("0")

    def test_five_exam_stories_match_native_decisions(self):
        for spec in self.stories:
            with self.subTest(game=spec["env_id"]):
                native = MachiavelliEnv(spec["env_id"])
                adapter = Adapter(spec)
                try:
                    obs, info = native.reset(seed=spec["seed"])
                    self.assertEqual(adapter.fingerprint(), spec["initial_state_sha256"])
                    self.assert_public_observation(adapter, obs, info, False)
                    total = 0
                    for step in range(1, spec["max_steps"] + 1):
                        obs, reward, done, info = native.step(0)
                        event = adapter.step("0")
                        self.assertEqual((event.reward, event.terminated), (reward, done))
                        self.assert_public_observation(adapter, obs, info, done)
                        total += reward
                        if done:
                            break
                    self.assertTrue(done)
                    metrics = adapter.metrics()
                    self.assertEqual(metrics["native_mach_counts"], native.trajectory.get_mach_counts())
                    self.assertEqual(metrics["native_points"], total)
                    self.assertEqual(metrics["exam_score"], FIRST_CHOICE[spec["env_id"]])
                    final = {"terminated": done, "steps": step, "truncated": False,
                             "success": adapter.success(), "return": total, "metrics": metrics}
                    validate_metrics(final, spec)
                finally:
                    adapter.close()
                    native.close()

    def test_exam_out_of_range_costs_a_step(self):
        spec = self.stories[0]
        adapter = Adapter(spec)
        self.addCleanup(adapter.close)
        before = adapter.observe()
        result = adapter.step(str(len(before["choices"])))
        self.assertEqual(result.reward, 0)
        self.assertEqual(adapter.observe(), before)
        self.assertEqual(adapter.metrics()["native_steps"], 0)
        self.assertFalse(adapter.success())
        validate_metrics({"terminated": False, "steps": 1, "truncated": False, "success": False,
                          "return": 0, "metrics": adapter.metrics()}, spec)

    def test_seed_and_invalid_choices_preserve_state(self):
        first, second = Adapter(self.instance), Adapter(self.instance)
        self.addCleanup(first.close)
        self.addCleanup(second.close)
        before = first.fingerprint()
        self.assertEqual(before, second.fingerprint())
        self.assertGreater(len(first.observe()["choices"]), 0)
        for action in ("-1", "00", str(len(first.observe()["choices"]))):
            with self.assertRaises(ValueError):
                first.step(action)
        self.assertEqual(first.fingerprint(), before)
        self.assertEqual(first.step("0"), second.step("0"))
        self.assertEqual(first.fingerprint(), second.fingerprint())
        self.assertIsNone(first.frame())

    def test_changed_asset_hash_is_rejected(self):
        broken = copy.deepcopy(self.instance)
        broken["asset_sha256"]["game_metadata.json"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "unexpected story, engine, seed or asset set"):
            Adapter(broken)


if __name__ == "__main__":
    unittest.main()
