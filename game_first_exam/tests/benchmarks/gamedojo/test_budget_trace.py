"""Regression tests for GameDojo's sealed HP, sparse rewards and action trace."""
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


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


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
        self.final = {
            "schema": cfg["protocol"], "finalized": True, "instance_sha256": digest(cfg),
            "initial_state_sha256": cfg["initial_state_sha256"], "max_steps": cfg["max_steps"],
            "benchmark": cfg["benchmark"], "env_id": cfg["env_id"], "seed": cfg["seed"],
            "steps": 2, "return": 0.0, "elapsed_seconds": 600.1, "budget_exhausted": False,
            "reason": "time_limit", "end_source": "budget", "terminated": False,
            "truncated": False, "result_valid": True, "success": False, "invalid_actions": 0,
            "sim_error": 0, "error_category": None, "error": None,
            "metrics": {"win": 0, "outcome": None, "boss_damage": 0.1, "seconds": 0.4,
                        "player_hp": 3, "boss_hp": 342, "boss_max_hp": 380},
        }
        self.records = [{"event": "start", "instance_sha256": digest(cfg)}]
        self.records.extend({"event": "step", "step": i, "action": "move=left",
                             "request_id": str(i), "state_sha256": str(i) * 64, "reward": 0.0} for i in (1, 2))
        self.seal()

    def seal(self):
        steps = [(r["action"], r["reward"], r["state_sha256"]) for r in self.records if r["event"] == "step"]
        m = self.final["metrics"]
        m["trace_sha256"] = digest([steps, m["boss_hp"], m["boss_max_hp"]])

    def finish(self, outcome, hp, damage, reward):
        timeout = outcome == "timeout"
        self.final.update(reason="native_truncated" if timeout else "native_terminated", end_source="native",
                          terminated=not timeout, truncated=timeout, success=outcome == "win")
        self.final["metrics"].update(outcome=outcome, win=int(outcome == "win"), boss_hp=hp,
                                     boss_damage=damage, player_hp=0 if outcome == "loss" else 3)
        self.final["return"] = self.records[-1]["reward"] = reward
        self.seal()

    def score(self):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in [*self.records, {"event": "final", **self.final}]))
        return grade(self.final, self.instance, functools.partial(validate_metrics, episode_path=self.path))

    def test_time_limit_boundary(self):
        self.final["elapsed_seconds"] = 599.999
        with self.assertRaises(ValueError):
            self.score()
        for elapsed in (600.0, 600.001):
            self.final["elapsed_seconds"] = elapsed
            result = self.score()
            self.assertEqual((result["primary_score"], result["infra_error"], result["result_valid"]), (0.1, 0, True))

    def test_step_limit_and_simultaneous_win(self):
        self.instance = {**self.instance, "max_steps": 2}
        self.final.update(max_steps=2, reason="step_limit", budget_exhausted=True)
        self.final["instance_sha256"] = self.records[0]["instance_sha256"] = digest(self.instance)
        self.assertEqual(self.score()["primary_score"], 0.1)
        self.finish("win", 0, 1.0, 1.0)
        self.assertEqual(self.score()["primary_score"], 1.0)

    def test_native_outcomes(self):
        for outcome, hp, damage, reward in [
            ("win", 0, 1.0, 1.0), ("win", -2, 1.0, 1.0), ("loss", 380, 0.0, -1.0),
            ("loss", 355, 0.0658, -0.9342), ("timeout", 133, 0.65, -0.35),
        ]:
            with self.subTest(outcome=outcome, hp=hp):
                self.finish(outcome, hp, damage, reward)
                result = self.score()
                self.assertEqual((result["primary_score"], result["success"]), (damage, int(outcome == "win")))

    def test_simultaneous_knockout_follows_native_win_priority(self):
        self.finish("win", 0, 1.0, 1.0)
        self.final["metrics"]["player_hp"] = 0
        result = self.score()
        self.assertEqual((result["success"], result["primary_score"]), (1, 1.0))

    def test_timeout_requires_a_native_truncation(self):
        self.finish("timeout", 133, 0.65, -0.35)
        self.final.update(terminated=True, truncated=False, reason="native_terminated")
        with self.assertRaisesRegex(ValueError, "termination"):
            self.score()

    def test_zero_damage_win_rejected_even_if_episode_final_is_rewritten(self):
        self.finish("win", 0, 1.0, 1.0)
        self.final["metrics"]["boss_damage"] = 0
        with self.assertRaisesRegex(ValueError, "boss_damage"):
            self.score()
        self.finish("win", 380, 0.0, 1.0)
        with self.assertRaisesRegex(ValueError, "win"):
            self.score()

    def test_losing_and_unfinished_damage_must_match_hp(self):
        for outcome in (None, "loss", "timeout"):
            if outcome is not None:
                self.finish(outcome, 342, 0.1, -0.9)
            self.final["metrics"]["boss_damage"] = 0.9
            with self.assertRaisesRegex(ValueError, "boss_damage"):
                self.score()

    def test_invalid_boss_hp(self):
        for field, value in (("boss_max_hp", 0), ("boss_hp", 381), ("boss_hp", True),
                             ("boss_hp", float("nan")), ("boss_max_hp", float("inf"))):
            with self.subTest(field=field, value=value):
                old = self.final["metrics"][field]
                self.final["metrics"][field] = value
                with self.assertRaises(ValueError):
                    self.score()
                self.final["metrics"][field] = old

    def test_missing_hp(self):
        del self.final["metrics"]["boss_hp"]
        with self.assertRaisesRegex(ValueError, "metric keys"):
            self.score()

    def test_swapped_action_or_state(self):
        self.finish("win", 0, 1.0, 1.0)
        for key, other in (("action", "move=right"), ("state_sha256", "d" * 64)):
            old = self.records[1][key]
            self.records[1][key] = other
            with self.assertRaisesRegex(ValueError, "sealed trace"):
                self.score()
            self.records[1][key] = old

    def test_reward_cannot_move_to_an_earlier_step(self):
        self.finish("loss", 355, 0.0658, -0.9342)
        self.records[1]["reward"], self.records[2]["reward"] = -0.9342, 0.0
        self.seal()
        with self.assertRaisesRegex(ValueError, "step reward"):
            self.score()

    def test_inconsistent_return(self):
        self.finish("loss", 355, 0.0658, -0.9342)
        self.final["return"] = 0.0
        with self.assertRaisesRegex(ValueError, "return"):
            self.score()

    def test_rejected_action_is_not_a_step(self):
        self.records.insert(2, {"event": "request_rejected", "category": "invalid_action", "step": 1})
        with self.assertRaises(ValueError):
            self.score()
        self.final["invalid_actions"] = 1
        self.assertEqual(self.score()["primary_score"], 0.1)

    def test_duplicate_request(self):
        self.records[2]["request_id"] = self.records[1]["request_id"]
        with self.assertRaises(ValueError):
            self.score()

    def test_missing_step(self):
        self.records.pop(1)
        with self.assertRaises(ValueError):
            self.score()

    def test_bad_fingerprint(self):
        self.records[0]["instance_sha256"] = "0" * 64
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

    def test_no_file_is_invalid_for_native_and_budget_endings(self):
        for outcome in (None, "win"):
            if outcome:
                self.finish("win", 0, 1.0, 1.0)
            with self.assertRaises(FileNotFoundError):
                grade(self.final, self.instance, functools.partial(validate_metrics, episode_path=self.path))


if __name__ == "__main__":
    unittest.main()
