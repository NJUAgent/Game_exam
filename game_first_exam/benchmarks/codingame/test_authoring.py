"""CodinGame's isolated practice and verifier boundary."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
with patch.object(sys, "path", [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime/submissions"), *sys.path]):
    import adapter
    from instance_schema import instance
    from sandbox import SubmissionError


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
