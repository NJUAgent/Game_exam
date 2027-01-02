"""Clock boundaries with the real game server and deterministic bridge responses."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "benchmarks/factorio"), str(ROOT / "runtime")]
from adapter import Adapter, Episode
from config_schema import register_instance_schema
import instance_schema
from session_clock import SessionGame
from verify import check


class SessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_instance_schema(instance_schema)

    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.now = 100
        self.cost = 0
        self.executions = self.tests = 0
        path, = (ROOT / "tasks/factorio").glob("factorio-steel-*/tests/instance.json")
        self.instance = json.loads(path.read_bytes())
        self.adapter = Adapter.__new__(Adapter)
        Episode.__init__(self.adapter, self.native, self.folder / "episode.json",
                         task_key=self.instance["env_id"], action_limit=64)
        self.adapter.initial_state_sha256 = self.instance["initial_state_sha256"]
        self.game = SessionGame(self.adapter, self.instance, self.folder, wall_clock=3600)
        self.adapter.game = self.game
        self.game.ready_at = 100
        self.game.clock_file = self.folder / "usage.json"
        self.game.clock_file.write_text(json.dumps({"t": 100, "time_left_s": 3600}))
        self.enterContext(patch("session_clock.time.monotonic", side_effect=lambda: self.now))
        self.enterContext(patch("session_clock.time.time", side_effect=lambda: self.now))
        self.addCleanup(self.game.close)

    def native(self, command, payload=None):
        if command == "execute":
            self.executions += 1
            self.now += self.cost
            return dict(reward=16, production_score=16, automated_production_score=16,
                        terminated=True, truncated=False, error_occurred=False,
                        windows=[dict(ticks=3600, dynamic={"steel-plate": n}) for n in (16, 0)])
        if command == "factory-test":
            self.tests += 1
            self.now += 90
            flow = {"iron-ore": 0, "iron-plate": 0, "steel-plate": 0}
            return dict(start=20, buildings=0, windows=[
                dict(tick=20 + n * 3600, intact=flow, empty=flow) for n in range(1, 9)])
        if command == "observe":
            return dict(entities=[], inventory=[], character_positions=[])
        return {"system_prompt": "API"}

    def grade(self, reason):
        self.assertEqual(self.tests, 0)
        self.game.close()
        self.assertEqual(self.tests, 1)
        self.assertEqual(self.game.final["reason"], reason)
        episode = json.loads(self.adapter.evidence.read_bytes())
        events = [json.loads(s) for s in (self.folder / "episode.jsonl").read_bytes().splitlines()]
        return check(self.instance, self.game.final, episode, events)

    def test_late_first_request_and_no_submission(self):
        self.now += 3600
        with self.assertRaises(ValueError):
            self.adapter.execute(1, "print(1)")
        self.assertEqual(self.executions, 0)
        self.assertEqual(self.grade("time_limit")["primary_score"], 0)

    def test_cross_deadline_commit_once_and_grade_current_factory(self):
        self.now += 3599
        self.cost = 7
        reply = self.adapter.execute(1, "print(1)")
        self.assertTrue(reply["done"])
        self.assertEqual(self.adapter.steps[0]["accepted_s"], 3599)
        self.assertEqual(self.adapter.steps[0]["completed_s"], 3606)
        self.assertEqual(self.adapter.execute(1, "print(1)")["step"], 1)
        with self.assertRaises(ValueError):
            self.adapter.dispatch("POST", "/submit", {"expected_step": 1, "action": "print(2)"})
        self.assertEqual(self.executions, 1)
        self.assertEqual(self.grade("time_limit")["primary_score"], 10)

    def test_last_action_crosses_cutoff(self):
        for n in range(1, 64):
            self.assertFalse(self.adapter.execute(n, "print(1)")["done"])
        self.now += 3599
        self.cost = 4
        self.assertTrue(self.adapter.execute(64, "print(1)")["done"])
        self.assertEqual(self.grade("step_limit")["steps"], 64)

    def test_monitor_cannot_restart_and_invalid_source_does_not_advance(self):
        self.now += 100
        self.assertEqual(self.adapter.status()["time_left_s"], 3500)
        self.game.clock_file.write_text(json.dumps({"t": 200, "time_left_s": 3600}))
        with self.assertRaises(ValueError):
            self.adapter.execute(1, "import math")
        self.assertEqual(self.adapter.status()["step"], 0)
        self.assertEqual(self.adapter.status()["time_left_s"], 3500)
        self.grade("agent_finished")
        self.assertEqual(self.adapter.control_elapsed_s, 100)

    def test_missing_sample_cannot_grant_a_second_hour(self):
        self.game.clock_file.unlink()
        self.now += 3601
        with self.assertRaises(ValueError):
            self.adapter.execute(1, "print(1)")
        self.grade("time_limit")


if __name__ == "__main__":
    unittest.main()
