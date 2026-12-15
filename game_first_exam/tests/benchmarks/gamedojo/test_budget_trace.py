"""Regression cases for a still-live fight at the public time limit."""
import functools
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / "runtime"), str(root / "benchmarks/gamedojo")]
from config_schema import register_instance_schema
from grade import grade
import instance_schema
from metric_rules import validate_metrics


class BudgetTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_instance_schema(instance_schema)
        src = root / "tasks/gamedojo/gamedojo-needle-warden-i01-standard/tests/instance.json"
        cls.instance = json.loads(src.read_text())

    def setUp(self):
        cfg = self.instance
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.path = Path(self.work.name) / "episode.jsonl"
        digest = hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        self.final = {
            "schema": cfg["protocol"], "finalized": True, "instance_sha256": digest,
            "initial_state_sha256": cfg["initial_state_sha256"], "max_steps": cfg["max_steps"],
            "benchmark": cfg["benchmark"], "env_id": cfg["env_id"], "seed": cfg["seed"],
            "steps": 2, "return": 0.0, "elapsed_seconds": 600.1, "budget_exhausted": False,
            "reason": "time_limit", "end_source": "budget", "terminated": False,
            "truncated": False, "result_valid": True, "success": False, "invalid_actions": 0,
            "sim_error": 0, "error_category": None, "error": None,
            "metrics": {"win": 0, "outcome": None, "boss_damage": 0.1, "seconds": 0.4, "player_hp": 3},
        }
        self.records = [{"event": "start", "instance_sha256": digest}]
        self.records.extend({"event": "step", "step": i, "action": "move=left",
                             "request_id": str(i), "state_sha256": "b" * 64, "reward": 0.0} for i in (1, 2))

    def score(self):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in [*self.records, {"event": "final", **self.final}]))
        return grade(self.final, self.instance, functools.partial(validate_metrics, episode_path=self.path))

    def test_time_limit_counts_as_valid_loss(self):
        result = self.score()
        self.assertEqual((result["primary_score"], result["infra_error"], result["result_valid"]), (0.1, 0, True))

    def test_missing_step(self):
        self.records.pop(1)
        with self.assertRaises(ValueError):
            self.score()

    def test_bad_fingerprint(self):
        self.records[0]["instance_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.score()

    def test_premature_cutoff(self):
        self.final["elapsed_seconds"] = 33
        with self.assertRaises(ValueError):
            self.score()

    def test_environment_error_is_not_zero(self):
        self.final.update(reason="environment_error", end_source="environment", sim_error=1, metrics=None,
                          success=None, result_valid=False, error_category="environment", error={"phase": "step"})
        result = self.score()
        self.assertFalse(result["result_valid"])
        self.assertIsNone(result["primary_score"])

    def test_inconsistent_success(self):
        self.final["metrics"]["win"] = 1
        self.final["success"] = True
        with self.assertRaises(ValueError):
            self.score()

    def test_no_file_is_invalid(self):
        with self.assertRaises(FileNotFoundError):
            grade(self.final, self.instance, functools.partial(validate_metrics, episode_path=self.path))

    def test_native_loss_and_win_are_unchanged(self):
        self.final.update(reason="native_terminated", end_source="native", terminated=True)
        for score, label, damage in [(0, "loss", 0.1), (1, "win", 1.0)]:
            self.final["success"] = bool(score)
            self.final["metrics"].update(outcome=label, win=score, boss_damage=damage)
            result = self.score()
            self.assertEqual(result["primary_score"], damage)
            self.assertEqual(result["success"], score)


if __name__ == "__main__":
    unittest.main()
