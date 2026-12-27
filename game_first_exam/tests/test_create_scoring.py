"""Engine-free regression tests for CREATE evidence and frozen settings."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "benchmarks/create")]
import instance_schema
from config_schema import register_instance_schema, validate_instance
from metric_rules import validate_metrics


class CreateScoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_instance_schema(instance_schema)

    def setUp(self):
        self.instances = {}
        for p in (ROOT / "tasks/create").glob("*/tests/instance.json"):
            config = json.loads(p.read_text())
            validate_instance(config)
            self.instances[config["family"]] = config
        self.assertEqual(len(self.instances), 4)

    def record(self, family="push-easy"):
        chain = family == "chain-expert"
        self.config = self.instances[family]
        self.metrics = dict(
            success=1, completion_score=100, native_steps=10, native_max_steps=31,
            native_return=9.5, native_done=True, goal_hit=1, target_hit=1,
            marker_hit_target=False, placed_tools=1, invalid_actions=1, blocked_actions=2,
            marker_goal_hits=int(chain), target_goal_hits=int(chain), chain_order_ok=True,
            goal_hit_step=8, target_hit_step=4, marker_goal_step=3 if chain else None,
            target_goal_step=5 if chain else None,
        )
        self.final = dict(metrics=self.metrics, success=True, steps=10, terminated=True,
                          truncated=False, reason="native_terminated")
        self.final["return"] = self.metrics["native_return"]

    def test_configuration_is_frozen(self):
        for change in [dict(tool_profile="curated-v1"), dict(min_tools=2),
                       dict(seed=1), dict(native_max_steps=30), dict(max_steps=15),
                       dict(early_stop_policy="first_goal"), dict(require_chain_order=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_instance({**self.instances["push-easy"], **change})

    def test_native_goal_can_precede_done(self):
        self.record()
        validate_metrics(self.final, self.config)
        self.metrics["native_done"] = False
        self.final.update(terminated=False, reason="time_limit")
        validate_metrics(self.final, self.config)
        self.final.update(reason="policy_stop")
        with self.assertRaises(ValueError):
            validate_metrics(self.final, self.config)

    def test_penalties_and_optional_contact_do_not_veto_success(self):
        self.record()
        validate_metrics(self.final, self.config)
        self.metrics["blocked_actions"] = 10
        with self.assertRaises(ValueError):
            validate_metrics(self.final, self.config)

    def test_ordered_chain_allows_same_step_and_rejects_reordered_evidence(self):
        self.record("chain-expert")
        self.metrics["marker_goal_step"] = self.metrics["target_goal_step"]
        validate_metrics(self.final, self.config)
        self.metrics["marker_goal_step"] += 1
        with self.assertRaises(ValueError):
            validate_metrics(self.final, self.config)
        self.metrics.update(success=0, completion_score=0, chain_order_ok=False)
        self.final["success"] = False
        validate_metrics(self.final, self.config)

    def test_optional_seesaw_subgoal(self):
        self.record("seesaw-hard")
        self.metrics.update(target_hit_step=0, target_goal_hits=1, target_goal_step=10)
        validate_metrics(self.final, self.config)

    def test_goal_step_and_native_ending_are_checked(self):
        for change in [dict(goal_hit_step=11), dict(native_done=False),
                       dict(target_hit_step=9), dict(goal_hit_step=None)]:
            self.record()
            self.metrics.update(change)
            with self.assertRaises(ValueError):
                validate_metrics(self.final, self.config)


if __name__ == "__main__":
    unittest.main()
