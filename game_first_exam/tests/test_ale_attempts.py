"""Exercise real live evidence and the isolated verifier without a Docker daemon."""
import json
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

GAMES = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GAMES / "runtime"), str(GAMES / "benchmarks/ale"), str(GAMES / "benchmarks/seaquest")]
import instance_schema
from adapter import Adapter
from attempt_grade import evaluate
from attempt_relay import GameEndpoint, Session
from config_schema import register_instance_schema
from server import Game
from submit import MAX_SOURCE_BYTES


class ALEAttemptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_instance_schema(instance_schema)
        task = GAMES / "tasks/seaquest/seaquest-rescue-i01-standard"
        cls.instance = json.loads((task / "tests/instance.json").read_bytes())
        cls.actions = json.loads((task / "solution/actions.json").read_bytes())

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.session = Session(self.root, self.instance, dict.fromkeys(instance_schema.EXTRA_AGENT_SERVICES))

    def play_prefix(self, channel, source, folder):
        game = Game.open(Adapter, self.instance, None, folder / "sim")
        try:
            for k, action in enumerate(self.actions[:int(source)]):
                game.submit(dict(action=action, expected_step=k, request_id=str(k)))
        finally:
            game.close()
        return {"controller_status": "exited", "controller_exit": 0}

    def test_best_of_three_refill_and_manifest(self):
        session = self.session
        self.assertIn("closed", session.submit(b"pass")["error"])
        session.start()
        self.assertIn("error", session.submit(b"a" * (MAX_SOURCE_BYTES + 1)))
        with patch.object(session, "play", self.play_prefix):
            for n, count in enumerate((50, 77, 0), 1):
                row = session.submit(str(count).encode())
                self.assertEqual(row["attempts_remaining"], 3 - n)
                self.assertEqual(row["primary_score"], 100 * (40 / 1200) if count == 77 else 0)
        self.assertIn("three attempts", session.submit(b"pass")["error"])
        session.seal()
        result = evaluate(self.root, self.instance)
        self.assertEqual(result["best_attempt"], 2)
        self.assertEqual(result["native_metrics"]["native_return"], 40)
        self.assertTrue(result["native_metrics"]["refill_completed"])
        self.assertAlmostEqual(result["primary_score"], 100 / 30)
        controller = self.root / "attempts/attempt-2/controller.py"
        self.assertEqual(controller.stat().st_mode & 0o777, 0o444)
        controller.chmod(0o600)
        controller.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "digest"):
            evaluate(self.root, self.instance)

    def test_cutoff_during_initialization_keeps_earlier_score(self):
        session = self.session
        session.start()
        with patch.object(session, "play", self.play_prefix):
            first = session.submit(b"77")
        with socket.create_server(("127.0.0.1", 0)) as listener, socket.create_connection(listener.getsockname()) as peer:
            session.workers["worker2"], _ = listener.accept()
            def late_reset(*args):
                session.deadline = time.monotonic() - 1
                return Adapter(*args)
            with patch("attempt_relay.Adapter", late_reset), patch(
                    "attempt_relay.GameEndpoint", lambda _, handler: GameEndpoint(("127.0.0.1", 0), handler)):
                last = session.submit(b"pass")
            self.assertEqual(peer.recv(1), b"")
        self.assertEqual(last["controller_status"], "deadline")
        self.assertEqual(last["reason"], "time_limit")
        self.assertIn("closed", session.submit(b"pass")["error"])
        session.seal()
        result = evaluate(self.root, self.instance)
        self.assertEqual(result["best_attempt"], 1)
        self.assertGreater(result["primary_score"], 0)
        self.assertEqual(result["primary_score"], first["primary_score"])
        trace = self.root / "attempts/attempt-1/sim/episode.jsonl"
        trace.write_text(trace.read_text().splitlines()[0] + "\n")
        with self.assertRaisesRegex(ValueError, "incomplete attempt trace"):
            evaluate(self.root, self.instance)

    def test_empty_manifest_requires_no_attempt_directories(self):
        self.session.seal()
        self.assertEqual(evaluate(self.root, self.instance)["reason"], "no_submission")
        (self.root / "attempts/attempt-1").mkdir()
        with self.assertRaisesRegex(ValueError, "directory set"):
            evaluate(self.root, self.instance)


if __name__ == "__main__":
    unittest.main()
