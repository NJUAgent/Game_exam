"""Regression coverage for the simulator-to-verifier evidence handoff."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
import episode_evidence as evidence


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data = Path(directory.name)
        instance_hash = hashlib.sha256(b"{}").hexdigest()
        self.final = dict(instance_sha256=instance_hash, steps=2, invalid_actions=1,
                          result_valid=True, metrics={}, **{"return": 1.0})
        self.events = [
            dict(event="start", instance_sha256=instance_hash),
            dict(event="request_rejected", category="invalid_action", step=0),
            dict(event="step", request_id="first", action="play", step=1, reward=-1, state_sha256="a"*64),
            dict(event="step", request_id="second", action="wait", step=2, reward=2, state_sha256="b"*64),
        ]
        self.write()

    def write(self, reseal=True):
        (self.data / "final.json").write_text(json.dumps(self.final))
        lines = [*self.events, dict(event="final", **self.final)]
        (self.data / "episode.jsonl").write_text("".join(json.dumps(row) + "\n" for row in lines))
        if reseal:
            evidence.seal(self.data)

    def test_complete_and_wrong_instance(self):
        self.assertEqual(evidence.verify(self.data, {})["steps"], 2)
        with self.assertRaises(ValueError):
            evidence.verify(self.data, {"seed": 42})

    def test_changed_action(self):
        self.events[-1]["action"] = "play"
        self.write(reseal=False)
        with self.assertRaises(ValueError):
            evidence.verify(self.data, {})

    def test_missing_step_before_collection(self):
        del self.events[2]
        self.write()
        with self.assertRaises(ValueError):
            evidence.verify(self.data, {})

    def test_repeated_request(self):
        self.events[-1]["request_id"] = "first"
        self.write()
        with self.assertRaises(ValueError):
            evidence.verify(self.data, {})

    def test_wrong_total(self):
        self.final["return"] = 3
        self.write()
        with self.assertRaises(ValueError):
            evidence.verify(self.data, {})

    def test_automatic_settlement(self):
        self.events.insert(3, dict(event="settlement", step=1, reason="time_limit"))
        self.final["metrics"] = dict(agent_steps=1, settlement_steps=1, control_end="time_limit")
        self.write()
        self.assertTrue(evidence.verify(self.data, {})["checked"])
        self.final["metrics"]["agent_steps"] = 0
        self.write()
        with self.assertRaises(ValueError):
            evidence.verify(self.data, {})


if __name__ == "__main__":
    unittest.main()
