"""Offline tests. Fixtures never represent a scored agent run."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmark_tools.direct_evidence import _check_seat, evidence_digest, recording_status


class TestDirectEvidence(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.trial = Path(tmp.name)
        self.logs = self.trial / "agent"
        (self.logs / "screens").mkdir(parents=True)
        self.data = self.trial / "artifacts/data"
        self.data.mkdir(parents=True)
        self.png = self.logs / "screens/000000.png"
        self.png.write_bytes(b"unit-test-frame")
        self.atif = self.logs / "trajectory.json"
        self.atif.write_bytes(b"{}")
        self.start = dict(input_mode="image", profile="view", model_name="test/name",
                          controller_sha256="locked")
        self.events = [
            dict(self.start, event="start"),
            dict(event="decision", step=0, request_id="abc", model="name-2026-01-01",
                 action="right", image="screens/000000.png"),
            dict(event="accepted", request_id="abc", step=1),
            dict(event="end", step=1, reason="done"),
        ]
        self.meta = dict(trajectory_complete=True,
                         direct=dict(self.start, trajectory_complete=True, accepted_actions=1))
        self.seal()
        self.native = self.data / "episode.jsonl"
        self.native.write_bytes(b'{"event":"step","request_id":"abc","action":"right"}\n'
                                b'{"event":"settlement"}\n{"event":"step","action":"wait"}\n')

    def seal(self):
        (self.logs / "direct.jsonl").write_text("".join(json.dumps(row) + "\n" for row in self.events))
        self.meta["direct_evidence_sha256"] = evidence_digest(self.logs)

    def verify(self, benchmark="mazebench"):
        return _check_seat(self.logs, self.meta, benchmark, "locked",
                           "image", "view", "test/name", self.trial)

    def test_deployment_and_fixture_are_distinct(self):
        self.assertFalse(self.verify())
        self.events[1]["model"] = "offline-test-fixture"
        self.seal()
        self.assertTrue(self.verify())

    def test_startup_failure_cannot_verify_a_model(self):
        self.events = [self.events[0], dict(event="end", step=0, reason="environment_error")]
        self.meta["direct"]["accepted_actions"] = 0
        self.native.write_bytes(b'{"event":"final","steps":0,"reason":"environment_error"}\n')
        self.seal()
        self.assertTrue(self.verify("gtagym"))
        self.assertTrue(self.verify("openra_rl"))

    def test_changed_or_missing_inputs(self):
        for file in (self.png, self.atif, self.logs / "direct.jsonl"):
            with self.subTest(file=file):
                original = file.read_bytes()
                file.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    self.verify()
                file.unlink()
                with self.assertRaises((ValueError, OSError)):
                    self.verify()
                file.write_bytes(original)

    def test_compare_sealed_actions_after_controller_check(self):
        self.events[1]["action"] = "left"
        self.seal()
        with self.assertRaisesRegex(ValueError, "sealed episode"):
            self.verify()

    def test_wrong_controller_or_view(self):
        for key in ("controller_sha256", "profile", "input_mode"):
            self.events[0] = dict(self.start, event="start")
            self.events[0][key] = "wrong"
            self.seal()
            with self.assertRaisesRegex(ValueError, "Wrong controller"):
                self.verify()

    def test_callback_rejection_and_stale_turn(self):
        self.events[2].update(match=1, turn=2)
        self.events[1:1] = [dict(self.events[1], request_id="early"),
                            dict(event="rejected", request_id="early", step=0, match=1, turn=1)]
        self.seal()
        self.assertFalse(self.verify("openra_rl"))
        self.events[4]["turn"] = 1
        self.seal()
        with self.assertRaisesRegex(ValueError, "Stale callback"):
            self.verify("openra_rl")

    def test_optional_recording_is_reported_separately(self):
        self.assertEqual(recording_status(self.trial)["status"], "missing")
        (self.data / "replay.mp4").write_bytes(b"corrupt")
        self.assertEqual(recording_status(self.trial)["status"], "invalid")
        self.assertFalse(self.verify())


if __name__ == "__main__":
    unittest.main()
