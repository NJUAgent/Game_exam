"""Exercises the research tasks through native Game.submit and the separate grade contract."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from freeze_chess_research import TASKS, RESEARCH, bindings, module

Adapter = bindings()
from config_schema import register_instance_schema, validate_instance
from grade import grade
from server import EnvironmentFault, Game

research_metrics = module("research_metrics", RESEARCH / "metric_rules.py")
register_instance_schema(module("research_schema_test", RESEARCH / "instance_schema.py"))


class ChessResearchTests(unittest.TestCase):
    def new_game(self, task):
        instance = json.loads((task / "tests/instance.json").read_text())
        self.assertEqual(instance, json.loads((task / "environment/sim/instance.json").read_text()))
        validate_instance(instance)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        folder = Path(directory.name)
        trace = folder / "chess_plies.jsonl"
        env = patch.dict(os.environ, {"CHESS_TRACE_PATH": str(trace), "CHESS_RESEARCH_VERIFY_TRACE": str(trace)})
        env.start()
        self.addCleanup(env.stop)
        game = Game(Adapter(instance), instance, folder, wall_clock=600)
        self.addCleanup(game.close)
        self.assertIsNone(game.final)
        return game, instance, trace

    def test_registered_tasks_replay_and_idempotency(self):
        tasks = sorted(path.parent for path in TASKS.glob("*/task.toml"))
        self.assertEqual(len(tasks), 6)
        for task in tasks:
            with self.subTest(task=task.name):
                game, instance, trace = self.new_game(task)
                shown = game.observe()
                self.assertEqual(shown["step"], 0)
                self.assertEqual(shown["observation"]["move_history_uci"], instance["opening_uci"])
                self.assertNotIn("opponent_seed", shown["observation"])
                self.assertEqual(trace.read_bytes(), b"")
                action = min(shown["observation"]["legal_moves"], key=int)
                payload = {"action": action, "expected_step": 0, "request_id": "round1"}
                response = game.submit(payload)
                self.assertEqual(game.submit(payload), response)
                self.assertEqual(response["step"], 1)
                self.assertEqual(len(trace.read_bytes().splitlines()), 2)
                game.close()
                result = grade(game.final, instance, research_metrics.validate_metrics)
                self.assertTrue(result["result_valid"])
                self.assertEqual(result["native_metrics"]["setup_plies"], 8)

    def test_illegal_valid_id_and_trace_tamper(self):
        game, instance, trace = self.new_game(TASKS / "chess-research-italian-h-standard")
        actions = game.observe()["observation"]["legal_moves"]
        missing = next(str(i) for i in range(4672) if str(i) not in actions)
        answer = game.submit({"action": missing, "expected_step": 0, "request_id": "invalid-move"})
        self.assertTrue(answer["done"])
        result = grade(game.final, instance, research_metrics.validate_metrics)
        self.assertEqual(result["primary_score"], 0)
        self.assertEqual(result["native_metrics"]["native_illegal_actions"], 1)
        row = json.loads(trace.read_bytes())
        a, b = list(row["legal_moves"])[:2]
        row["legal_moves"][a], row["legal_moves"][b] = row["legal_moves"][b], row["legal_moves"][a]
        tampered = (json.dumps(row) + "\n").encode()
        trace.write_bytes(tampered)
        final = deepcopy(game.final)
        final["metrics"]["trace_sha256"] = hashlib.sha256(tampered).hexdigest()
        with self.assertRaisesRegex(ValueError, "action map"):
            grade(final, instance, research_metrics.validate_metrics)

    def test_slow_trusted_opponent_creates_infrastructure_result(self):
        game, instance, _ = self.new_game(TASKS / "chess-research-italian-s-standard")
        action = next(iter(game.observe()["observation"]["legal_moves"]))
        with patch("research_adapter.time", wraps=__import__("time")) as local_time:
            local_time.monotonic.side_effect = [0, 3]
            with self.assertRaises(EnvironmentFault):
                game.submit({"action": action, "expected_step": 0, "request_id": "deadline"})
        outcome = grade(game.final, instance, research_metrics.validate_metrics)
        self.assertEqual(outcome["infra_error"], 1)
        self.assertIsNone(outcome["primary_score"])

    def test_bridge_published_observation_recovers_only_completed_steps(self):
        task = TASKS / "chess-research-italian-h-standard"
        bridge = module("research_bridge_unit", task / "environment/bridge.py")
        with TemporaryDirectory() as directory:
            bridge.AUDIT = Path(directory) / "audit.jsonl"
            for step in (0, 1):
                bridge.audit_submit({"request_id": f"turn-{step}", "expected_step": step, "action": "20"}, failed=True)
            bridge.audit_observation(b'{"step":1}')
            rows = [json.loads(line) for line in bridge.AUDIT.read_bytes().splitlines()]
            self.assertEqual([row["event"] for row in rows],
                             ["transport_error", "transport_error", "response_available"])
            self.assertEqual(rows[-1]["request_id"], "turn-0")
            self.assertEqual(bridge._pending, {("turn-1", 1, "20")})

    def test_invalid_opening_and_policy_rejected(self):
        instance = json.loads((TASKS / "chess-research-italian-h-standard/tests/instance.json").read_text())
        for key, value in (("opening_uci", ["e2e4"]), ("opponent_policy", "unregistered"), ("opponent_seed", 0)):
            with self.assertRaises(ValueError):
                validate_instance({**instance, key: value})


if __name__ == "__main__":
    unittest.main()
