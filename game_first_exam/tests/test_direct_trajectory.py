"""Check the Harbor post-run conversion without Docker or a provider."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harbor.models.agent.context import AgentContext
from harbor.models.trajectories import Trajectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from agents.direct.trajectory import populate


class DirectTrajectoryTests(unittest.TestCase):
    def setUp(self):
        self.logs = Path(self.enterContext(tempfile.TemporaryDirectory())) / "agent"
        self.logs.mkdir()
        self.source = self.logs / "direct.jsonl"
        self.output = self.logs / "trajectory.json"
        self.context = AgentContext(metadata={"prior": True})
        self.start = dict(event="start", instruction="Choose a move", input_mode="text",
                          model_name="deepseek/deepseek-flash", profile="player-crop-9x9-v1",
                          controller_sha256="a" * 64, extra_field="ignored")
        self.decision = dict(event="decision", step=0, request_id="m0", prompt="Map\u2028@", image=None,
                             latency_ms=3.5, action="E", text="E\n", model="deepseek-flash",
                             finish_reason="stop", input_tokens=10, cache_tokens=0, output_tokens=1)
        self.accepted = dict(event="accepted", step=1, request_id="m0", done=False)

    def convert(self, *events, tail=b""):
        data = b"".join((json.dumps(row, ensure_ascii=False) + "\n").encode() for row in (self.start, *events))
        self.source.write_bytes(data + tail)
        populate(self.logs, self.context, "0.1.0")
        return Trajectory.model_validate_json(self.output.read_bytes())

    def test_complete(self):
        trajectory = self.convert(
            self.decision, self.accepted,
            dict(self.decision, request_id="m1", step=1, latency_ms=2.0, cache_tokens=8),
            dict(self.accepted, request_id="m1", step=2, done=True),
            dict(event="end", reason="game_done", step=2))
        self.assertEqual([s.source for s in trajectory.steps], ["system", "user", "agent", "user", "agent"])
        self.assertEqual(trajectory.steps[1].message, "Map\u2028@")
        self.assertEqual(trajectory.steps[2].message, "E\n")
        self.assertEqual(trajectory.steps[2].metrics.cached_tokens, 0)
        last = trajectory.steps[-1].extra
        self.assertTrue(last["accepted"] and last["done"])
        self.assertEqual((last["request_id"], last["step"], last["next_step"]), ("m1", 1, 2))
        self.assertEqual(self.context.metadata["direct"], trajectory.extra)
        self.assertEqual(self.context.metadata["agent_stop_reason"], "game_done")
        self.assertEqual(self.context.metadata["model_finish_reason"], "stop")
        self.assertTrue(self.context.metadata["trajectory_complete"])
        self.assertTrue(self.context.metadata["prior"])
        self.assertNotIn("extra_field", trajectory.extra)
        self.assertEqual(trajectory.extra["model_calls"], 2)
        self.assertEqual(trajectory.extra["accepted_actions"], 2)
        self.assertEqual(trajectory.extra["latency_ms"], 5.5)
        self.assertEqual(trajectory.extra["reason"], "game_done")
        self.assertEqual(trajectory.extra["model_finish_reason"], "stop")
        self.assertTrue(trajectory.extra["trajectory_complete"])
        self.assertEqual(trajectory.final_metrics.total_steps, 5)
        self.assertEqual(self.context.n_input_tokens, 20)
        self.assertEqual(self.context.n_cache_tokens, 8)
        self.assertEqual(self.context.n_output_tokens, 2)
        self.assertIsNone(self.context.cost_usd)
        estimate = trajectory.extra["estimated_usd"]
        self.assertAlmostEqual(estimate["peak"], (12 * 0.3 + 8 * 0.006 + 2 * 1.2) / 1e6, places=10)
        self.assertEqual(estimate["off_peak"] * 2, estimate["peak"])
        self.assertEqual(self.context.model_usage["deepseek-flash"].n_input_tokens, 20)

    def test_image_and_incomplete_tail(self):
        self.start.update(input_mode="image", profile="native-rgb-v1")
        decision = dict(self.decision, image="screens/000000.png", cache_tokens=None, action="FIRE", text="FIRE")
        trajectory = self.convert(decision, tail=b'{"event":"acce')
        self.assertEqual(trajectory.steps[1].message[1].source.path, "screens/000000.png")
        self.assertEqual(trajectory.extra["reason"], "invalid_or_truncated_log")
        self.assertFalse(trajectory.extra["trajectory_complete"])
        self.assertFalse(trajectory.steps[-1].extra["accepted"])
        self.assertEqual(trajectory.extra["accepted_actions"], 0)
        self.assertIsNone(self.context.n_cache_tokens)
        self.assertIsNone(trajectory.extra["estimated_usd"])
        self.assertEqual(self.context.n_input_tokens, 10)

    def test_unconfirmed_or_mismatched_decisions(self):
        interrupted = self.convert(self.decision)
        self.assertEqual(interrupted.extra["reason"], "interrupted")
        self.assertFalse(interrupted.extra["trajectory_complete"])
        for bad in [dict(self.accepted, request_id="other"), dict(self.accepted, step=2)]:
            self.assertFalse(self.convert(self.decision, bad).steps[-1].extra["accepted"])
        duplicate = self.convert(self.decision, self.accepted, self.accepted)
        self.assertEqual(duplicate.extra["accepted_actions"], 1)
        self.assertEqual(duplicate.extra["reason"], "invalid_or_truncated_log")
        invalid = self.convert(dict(self.decision, action=None, text="?"), dict(event="end", reason="invalid_action", step=0))
        self.assertEqual(invalid.extra["model_calls"], 1)
        self.assertEqual(invalid.extra["accepted_actions"], 0)
        self.assertTrue(invalid.extra["trajectory_complete"])

    def test_end_must_match_confirmed_steps_and_be_last(self):
        end = dict(event="end", step=1, reason="decision_limit")
        for events in [(end,), (self.decision, self.accepted, end, end), (dict(self.decision, step=3),)]:
            trajectory = self.convert(*events)
            self.assertFalse(trajectory.extra["trajectory_complete"])
            self.assertEqual(trajectory.extra["reason"], "invalid_or_truncated_log")

    def test_limits_and_untrusted_paths(self):
        self.source.symlink_to(self.logs.parent / "outside")
        populate(self.logs, self.context, "0.1.0")
        self.assertFalse(self.output.exists())
        self.assertFalse(self.context.metadata["trajectory_complete"])
        self.source.unlink()
        with patch("agents.direct.trajectory._MAX_LOG", 400):
            self.assertEqual(self.convert(self.decision).extra["reason"], "log_limit")
        self.start["input_mode"] = "image"
        self.assertEqual(len(self.convert(dict(self.decision, image="screens/../../secret")).steps), 1)


if __name__ == "__main__":
    unittest.main()
