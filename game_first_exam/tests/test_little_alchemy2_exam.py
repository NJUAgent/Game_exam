"""Public regression tests. All Harbor records live in isolated temporary directories."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/little_alchemy2"))
import score_exam as exam
from config_schema import validate_instance
from grade import grade
from metric_rules import validate_metrics

TASKS = ROOT / "game_first_exam/tasks/little-alchemy2"
AGENT = {"name": "test", "model_name": "fixture"}
INITIAL = {"earth", "air", "fire", "water"}


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data), encoding="utf-8")


def final_record(spec, steps, inventory, credit, complete=False):
    discoveries = len(inventory) - 4
    targeted = bool(spec["targets"])
    terminated = targeted and complete
    return {"schema": spec["protocol"], "finalized": True, "benchmark": spec["benchmark"],
            "env_id": spec["env_id"], "seed": spec["seed"], "max_steps": spec["max_steps"],
            "instance_sha256": hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
            "initial_state_sha256": spec["initial_state_sha256"], "success": complete, "terminated": terminated,
            "truncated": False, "steps": steps, "return": credit if targeted else discoveries, "invalid_actions": 0,
            "reason": "native_terminated" if terminated else "step_limit" if steps == spec["max_steps"] else "agent_finished",
            "end_source": "native" if terminated else "budget" if steps == spec["max_steps"] else "agent",
            "budget_exhausted": steps == spec["max_steps"], "result_valid": True, "error_category": None,
            "error": None, "sim_error": 0, "elapsed_seconds": 1,
            "metrics": {"discoveries": discoveries, "inventory_size": len(inventory), "attempts": steps,
                        "inventory": sorted(inventory), "achieved": sorted(spec["targets"].keys() & inventory),
                        "points": credit}}


class ExamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.tasks = exam.frozen()
        cls.names = list(cls.tasks)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name)

    def job(self, name, count=1, names=None, empty=False):
        job = self.tmp / name
        entries, paths = [], []
        for key in names or self.names:
            spec, digest = self.tasks[key]
            task = {"name": key, "digest": digest, "path": str(TASKS / key)}
            paths.append({"path": task["path"]})
            for n in range(count):
                entry = {"task": task, "agent": AGENT, "timeout_multiplier": 1,
                         "verifier": {"environment_mode": "separate"}}
                entries.append(entry)
                trial = job / f"{key}-{n}"
                inventory = INITIAL if empty else INITIAL | (set(spec["targets"]) or {"steam"})
                credit = 0 if empty else 100 if spec["targets"] else 1.25
                final = final_record(spec, spec["max_steps"], inventory, credit, credit == 100)
                metrics = grade(final, spec, validate_metrics)
                rewards = {k: v for k, v in metrics.items() if isinstance(v, (int, float))}
                cfg = {"task": task, "trial_name": trial.name, "agent": AGENT, "job_id": name}
                write(trial / "lock.json", entry)
                write(trial / "config.json", cfg)
                write(trial / "result.json", {"id": name + trial.name, "task_name": key, "trial_name": trial.name,
                                              "agent_info": {"name": "test", "model_info": {"name": "fixture"}},
                                              "verifier_environment_mode": "separate",
                                              "config": cfg, "verifier_result": {"rewards": rewards}})
                write(trial / "verifier/metrics.json", metrics)
                write(trial / "verifier/reward.json", rewards)
                write(trial / "artifacts/data/final.json", final)
                events = [{"event": "start", "instance_sha256": final["instance_sha256"]}]
                for i in range(1, final["steps"] + 1):
                    events.append({"event": "step", "step": i, "action": "fixture+fixture", "request_id": str(i),
                                   "state_sha256": "1" * 64, "reward": final["return"] if i == final["steps"] else 0})
                events.append({"event": "final", **final})
                (trial / "artifacts/data/episode.jsonl").write_text("\n".join(map(json.dumps, events)))
        write(job / "config.json", {"n_attempts": count, "agents": [AGENT], "tasks": paths})
        write(job / "lock.json", {"trials": entries})
        write(job / "result.json", {"id": name})
        return job

    def test_tasks_and_prompts(self):
        self.assertEqual(len(self.names), 5)
        self.assertEqual([s["max_steps"] for s, _ in self.tasks.values()], [100, 60, 60, 100, 100])
        self.assertEqual([list(s["targets"].values()) for s, _ in self.tasks.values()],
                         [[], *[[10, 20, 30, 40]] * 2, *[[10, 15, 20, 20, 35]] * 2])
        for name, (spec, _) in self.tasks.items():
            body = (TASKS / name / "instruction.md").read_text(encoding="utf-8")
            self.assertIn(f"at most {spec['max_steps']} combinations", body)
            for item, points in spec["targets"].items():
                self.assertIn(f"| `{item}` | {points} |", body)
            for asset in spec["release"]["asset_sha256"]:
                self.assertFalse(list((TASKS / name).rglob(asset)))
            for changes in ({"max_steps": 101}, {"release": {}}, {"targets": {"x": 100}}, {"challenge": "old"}):
                with self.assertRaises(ValueError):
                    validate_instance({**spec, **changes})

    def test_inventory_growth_bound(self):
        spec = self.tasks[self.names[0]][0]
        for steps, new in [(0, 6), (1, 7), (45, 46), (94, 96), (100, 106)]:
            extra = ["metal", "time"] + [f"item{i}" for i in range(new-2)]
            with self.assertRaisesRegex(ValueError, "inventory growth"):
                grade(final_record(spec, steps, INITIAL | set(extra), min(100, 1.25 * new), new >= 80),
                      spec, validate_metrics)
        for steps, new in [(46, 47), (95, 97), (100, 102)]:
            extra = ["metal", "time"] + [f"item{i}" for i in range(new-2)]
            grade(final_record(spec, steps, INITIAL | set(extra), min(100, 1.25 * new), new >= 80),
                  spec, validate_metrics)

    def test_partial_points(self):
        spec = self.tasks[self.names[-1]][0]
        final = final_record(spec, 50, INITIAL | {"moon", "rocket", "space station", "steam"}, 45)
        self.assertEqual(grade(final, spec, validate_metrics)["primary_score"], 45)
        for changes in ({"points": 80}, {"achieved": ["moon", "moon"]}, {"inventory": []}):
            with self.assertRaises(ValueError):
                grade({**final, "metrics": {**final["metrics"], **changes}}, spec, validate_metrics)

    def test_sample_full_and_zero(self):
        sample = self.job("one")
        s = exam.score([sample])
        self.assertEqual(s["sample_100"], 80.25)
        self.assertIsNone(s["score_100"])
        self.assertFalse(s["complete"])
        self.assertEqual(exam.score([self.job("three", 3)])["score_100"], 80.2)
        self.assertEqual(exam.score([self.job("zero", 3, empty=True)])["score_100"], 0)
        with self.assertRaises(ValueError):
            exam.score([sample, sample])
        with self.assertRaises(ValueError):
            exam.score([sample, self.job("more", 3)])

    def test_missing_evidence_cannot_be_replaced(self):
        job = self.job("full", 3)
        (job / (self.names[0]+"-0") / "artifacts/data/final.json").unlink()
        res = exam.score([job, self.job("extra", names=self.names[:1])])
        self.assertEqual(res["graded"], 15)
        self.assertTrue(res["unresolved"])
        self.assertIsNone(res["score_100"])

    def test_infrastructure_and_timeout(self):
        job = self.job("full", 3)
        path = job / (self.names[0]+"-0") / "result.json"
        result = exam.read(path)
        write(path, {**result, "exception_info": {"exception_type": "AgentTimeoutError"}})
        self.assertTrue(exam.score([job])["complete"])
        write(path, {**result, "verifier_result": None, "exception_info": {"exception_type": "VerifierTimeoutError"}})
        self.assertEqual(exam.score([job])["graded"], 14)
        res = exam.score([job, self.job("replace", names=self.names[:1])])
        self.assertTrue(res["complete"])
        self.assertEqual(len(res["voids"]), 1)

    def test_effective_execution(self):
        job = self.job("one")
        trial = job / (self.names[0]+"-0")
        result = exam.read(trial / "result.json")
        cfg = result["config"]
        for changes in ({"agent_info": {"name": "test", "model_info": {"name": "other"}}},
                        {"verifier_environment_mode": "same"},
                        {"config": {**cfg, "environment": {"override_cpus": 8}}},
                        {"config": {**cfg, "source_trial": "another"}}):
            write(trial / "result.json", {**result, **changes})
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                exam.score([job])
        write(trial / "result.json", result)
        write(trial / "config.json", {**cfg, "timeout_multiplier": 2})
        with self.assertRaises(ValueError):
            exam.score([job])
        (trial / "config.json").unlink()
        self.assertIsNone(exam.score([job])["sample_100"])

    def test_tamper(self):
        job = self.job("set")
        first = job / (self.names[0]+"-0")
        second = job / (self.names[1]+"-0")
        for rel in ("verifier/metrics.json", "artifacts/data/final.json", "verifier/reward.json",
                    "artifacts/data/episode.jsonl", "config.json", "lock.json", "result.json"):
            file = first / rel
            original = file.read_bytes()
            file.write_bytes((second / rel).read_bytes())
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                exam.score([job])
            file.write_bytes(original)
        result = exam.read(first / "result.json")
        for key, value in (("agent_timeout_multiplier", 2), ("job_id", "other"), ("agent", {"name": "other"})):
            write(first / "result.json", {**result, "config": {**result["config"], key: value}})
            with self.assertRaises(ValueError):
                exam.score([job])


if __name__ == "__main__":
    unittest.main()
