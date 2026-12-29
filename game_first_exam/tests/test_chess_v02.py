"""v0.2 contract through the native simulator and the separate scorer."""
import hashlib
import os
import random
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from freeze_chess_research import bindings, module, RESEARCH  # noqa: E402

V02 = ROOT / "game_first_exam/benchmarks/chess-v02"
TASKS = ROOT / "game_first_exam/tasks/chess-v02"
bindings()
sys.path.insert(0, str(V02))
module("base_opponent_policy", RESEARCH / "opponent_policy.py")
module("opponent_policy", V02 / "opponent_policy.py")
module("chess_research_adapter", RESEARCH / "adapter.py")
module("chess_research_metrics", RESEARCH / "metric_rules.py")
from config_schema import register_instance_schema, validate_instance  # noqa: E402
from clock import TRACE, WALL_SECONDS, monitor_deadline, verify_admission  # noqa: E402
from grade import grade  # noqa: E402
from strict_server import StrictGame  # noqa: E402

register_instance_schema(module("chess_v02_schema", V02 / "instance_schema.py"))
adapter = module("chess_v02_adapter", V02 / "adapter.py").Adapter
metrics = module("chess_v02_metrics", V02 / "metric_rules.py").validate_metrics


class ChessV02Tests(unittest.TestCase):
    def test_frozen_suite(self):
        instances = [json.loads(p.read_text()) for p in sorted(TASKS.glob("*/tests/instance.json"))]
        self.assertEqual(len(instances), 7)
        for instance in instances:
            self.assertEqual(instance["max_steps"], 128)
            self.assertEqual(validate_instance(instance), instance)
            if instance["family"] == "research-s2-512":
                with patch("stockfish_policy.trusted_engine") as engine:
                    game = adapter(instance)
                    engine.assert_called()
            else:
                game = adapter(instance)
            try:
                self.assertEqual(game.fingerprint(), instance["initial_state_sha256"])
            finally:
                game.close()

    def test_stockfish_close_drains_singleton_once(self):
        import stockfish_policy

        with patch.object(stockfish_policy, "_engine") as engine:
            stockfish_policy.close_trusted_engine()
            stockfish_policy.close_trusted_engine()
            engine.close.assert_called_once_with()
            self.assertIsNone(stockfish_policy._engine)

    def test_monitor_clock_parsing(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "usage.json"
            path.write_text('{"time_limit_s": 600, "deadline_utc": "1970-01-01T00:10:00Z"}')
            self.assertEqual(monitor_deadline(path), WALL_SECONDS * 10**9)
            path.write_text('{"time_limit_s": 601, "deadline_utc": "1970-01-01T00:10:00Z"}')
            with self.assertRaises(ValueError):
                monitor_deadline(path)

    def test_admission_before_deadline_and_independent_grade(self):
        task = TASKS / "chess-v02-italian-h-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        cutoff = 2 * WALL_SECONDS * 10**9
        with TemporaryDirectory() as folder:
            path = Path(folder)
            chess_trace = str(path / "chess_plies.jsonl")
            env = {"CHESS_TRACE_PATH": chess_trace, "CHESS_RESEARCH_VERIFY_TRACE": chess_trace,
                   "CHESS_CLOCK_DIR": str(path)}
            with patch.dict(os.environ, env), patch("strict_server.monitor_deadline", return_value=cutoff), \
                    patch("strict_server.time.time_ns", return_value=cutoff - 1) as now:
                game = StrictGame(adapter(instance), instance, path, wall_clock=600)
                self.addCleanup(game.close)
                move = next(iter(game.observe()["observation"]["legal_moves"]))
                attempt = {"action": move, "expected_step": 0, "request_id": "first"}
                reply = game.submit(attempt)
                self.assertEqual(game.submit(attempt), reply)
                now.return_value = cutoff
                with self.assertRaisesRegex(ValueError, "episode closed"):
                    game.submit(dict(attempt, request_id="late", expected_step=1))
                self.assertEqual(game.final["reason"], "time_limit")
                self.assertEqual(game.final["steps"], 1)
                self.assertTrue(grade(game.final, instance, metrics)["result_valid"])
                rows = [json.loads(line) for line in (path / TRACE).read_text().splitlines()]
                self.assertEqual([row["event"] for row in rows], ["accepted", "sealed"])
                rows[0]["at_ns"] = cutoff
                with self.assertRaisesRegex(ValueError, "invalid Chess action admission"):
                    verify_admission(rows, game.final)
                with self.assertRaisesRegex(ValueError, "missing trusted"):
                    verify_admission([], game.final)

    def test_french_threefold_uses_opening_history_and_rejects_tampering(self):
        # A reproducible controller against the frozen French H opponent.
        task = TASKS / "chess-v02-french-h-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        cutoff = 2 * WALL_SECONDS * 10**9
        controller = random.Random(8)
        with TemporaryDirectory() as folder:
            output = Path(folder)
            trace = output / "chess_plies.jsonl"
            env = {"CHESS_TRACE_PATH": str(trace), "CHESS_VERIFY_TRACE": str(trace),
                   "CHESS_RESEARCH_VERIFY_TRACE": str(trace), "CHESS_CLOCK_DIR": folder}
            with patch.dict(os.environ, env), patch("strict_server.monitor_deadline", return_value=cutoff), \
                    patch("strict_server.time.time_ns", return_value=cutoff - 1), \
                    patch("server.Recorder"):
                game = StrictGame(adapter(instance), instance, output, wall_clock=WALL_SECONDS)
                try:
                    snapshot = game.observe()
                    self.assertEqual(snapshot["step"], 0)
                    self.assertEqual(snapshot["observation"]["move_history_uci"], instance["opening_uci"])
                    while not snapshot["done"]:
                        legal = snapshot["observation"]["legal_moves"]
                        action = controller.choice(sorted(legal, key=legal.__getitem__))
                        snapshot = game.submit({"action": action, "expected_step": snapshot["step"],
                                                "request_id": str(snapshot["step"])})
                    final = game.final
                    self.assertEqual(final["steps"], 104)
                    self.assertEqual(final["metrics"]["setup_plies"], 8)
                    self.assertEqual(final["metrics"]["draw_reason"], "threefold_repetition")
                    self.assertEqual(grade(final, instance, metrics)["primary_score"], 50)
                    with self.assertRaisesRegex(ValueError, "episode closed"):
                        game.submit({"action": action, "expected_step": final["steps"], "request_id": "closed"})

                    sealed = trace.read_bytes()
                    trace.write_bytes(sealed + b"\n")
                    with self.assertRaisesRegex(ValueError, "trace digest mismatch"):
                        metrics(final, instance)

                    rows = [json.loads(line) for line in sealed.splitlines()]
                    rows[0]["fen_before"] = rows[0]["fen_after"]
                    tampered = ("\n".join(map(json.dumps, rows)) + "\n").encode()
                    trace.write_bytes(tampered)
                    final["metrics"]["trace_sha256"] = hashlib.sha256(tampered).hexdigest()
                    with self.assertRaisesRegex(ValueError, "action map or decision differs"):
                        metrics(final, instance)
                finally:
                    game.close()

    def test_missing_monitor_fails_closed(self):
        task = TASKS / "chess-v02-standard-start-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        with TemporaryDirectory() as folder, patch("strict_server.monitor_deadline", side_effect=OSError):
            path = Path(folder)
            with patch.dict(os.environ, {"CHESS_TRACE_PATH": str(path / "chess_plies.jsonl")}):
                game = StrictGame(adapter(instance), instance, path, wall_clock=600)
                move = next(iter(game.observe()["observation"]["legal_moves"]))
                with self.assertRaisesRegex(ValueError, "clock is not ready"):
                    game.submit({"action": move, "expected_step": 0, "request_id": "first"})
                game.close()
                self.assertEqual(game.final["reason"], "environment_error")
                self.assertEqual(game.final["steps"], 0)


if __name__ == "__main__":
    unittest.main()
