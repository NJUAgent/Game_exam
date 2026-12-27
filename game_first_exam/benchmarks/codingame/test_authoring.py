"""CodinGame's isolated practice and verifier boundary."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

import practice
import practice_client

ROOT = Path(__file__).resolve().parents[3]
with patch.object(sys, "path", [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime/submissions"), *sys.path]):
    import adapter
    from instance_schema import instance
    from sandbox import SubmissionError


@contextmanager
def practice_pair():
    with socket.create_server(("127.0.0.1", 0)) as server:
        with socket.create_connection(server.getsockname(), timeout=2) as client:
            peer, _ = server.accept()
            with peer:
                yield client, peer


class PracticeTransportTests(unittest.TestCase):
    def test_upgrade_preserves_first_line_in_both_directions(self):
        for port in (8787, 8788):
            with self.subTest(port=port), practice_pair() as (client, peer):
                def serve():
                    practice.accept_practice(peer, port)
                    peer.settimeout(2)
                    peer.sendall(b"first line\n")
                    with peer.makefile("rb") as incoming:
                        return incoming.readline()

                with ThreadPoolExecutor(max_workers=1) as worker:
                    reply = worker.submit(serve)
                    with patch.object(socket, "create_connection", return_value=client) as dial:
                        with practice_client.connect(port) as stream, stream.makefile("rb") as incoming:
                            dial.assert_called_once_with(("sim", port), timeout=10)
                            stream.settimeout(2)
                            self.assertEqual(incoming.readline(), b"first line\n")
                            stream.sendall(b"action\n")
                    self.assertEqual(reply.result(timeout=3), b"action\n")

    def test_reject_unidentified_or_misdirected_connection(self):
        for request in (b"start\n", b"GET /practice HTTP/1.1\r\nHost: sim:8788\r\n"
                         b"Connection: Upgrade\r\nUpgrade: codingame-practice/1\r\n\r\n"):
            with self.subTest(request=request), practice_pair() as (client, peer):
                client.sendall(request)
                client.shutdown(socket.SHUT_WR)
                with self.assertRaises(ValueError):
                    practice.accept_practice(peer, 8787)

    def test_reject_non_upgrade_response(self):
        with practice_pair() as (client, peer):
            peer.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
            with patch.object(socket, "create_connection", return_value=client):
                with self.assertRaisesRegex(RuntimeError, "rejected"):
                    practice_client.connect(8787)
            self.assertEqual(client.fileno(), -1)


class AuthoringTests(unittest.TestCase):
    def test_restricted_authoring(self):
        with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]), tempfile.TemporaryDirectory() as tmp:
            import game_network
            import task_conventions as tc
            from game_instructions import target

            original = tc.task_dir("codingame-one-ants-standard")
            source = (original / "task.toml").read_bytes()
            task = game_network.stage(original, Path(tmp), "restricted", instruction_target=target("codex"))
            config = tc.task_toml(task)
            self.assertEqual(config["agent"]["allowed_hosts"], ["sim"])
            self.assertEqual(config["verifier"]["network_mode"], "no-network")
            self.assertEqual(set(game_network.validate(task, config)), {"main", "sim", "rcb_monitor"})
            self.assertIn("Work offline", (task / "instruction.md").read_text())
            self.assertEqual(source, (original / "task.toml").read_bytes())

    def test_practice_receipts_and_snapshot(self):
        cfg = instance("one", "blockout")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data, source = root / "data", root / "output"
            data.mkdir()
            source.mkdir()
            bot = source / "bot.py"
            bot.write_text("pass")
            (data / "summary.json").write_text(json.dumps(dict(
                exam="blockout", revision=cfg["engine_commit"], condition="practice", matches=[], sealed_ns=2)))
            log = data / "practice-receipts.json"
            log.write_text("[]")
            replay = data / "practice-000.json"
            replay.write_text(json.dumps(dict(views=["v"], scores={"0": 0})))
            receipt = dict(exam="blockout", views=1, scores=[0], finished_ns=1,
                           native_sha256=hashlib.sha256(replay.read_bytes()).hexdigest())

            def evaluate():
                with patch.object(adapter, "Path", return_value=data):
                    return adapter.evaluate(cfg, source, None, None)

            with self.assertRaises(SubmissionError):
                evaluate()
            log.write_text(json.dumps([receipt]))
            # Losing practice is allowed. It never awards formal points.
            self.assertEqual(evaluate()["submission_ready"], 1)
            bot.write_text("if")
            with self.assertRaises(SubmissionError):
                evaluate()
            bot.write_text("pass")
            log.write_text(json.dumps([{**receipt, "scores": [1]}]))
            with self.assertRaises(ValueError):
                evaluate()
            log.write_text(json.dumps([receipt]))
            replay.write_text("{}")
            with self.assertRaises(ValueError):
                evaluate()
