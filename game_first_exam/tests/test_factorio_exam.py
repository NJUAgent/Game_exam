"""Exercise the frozen Factorio edition and Harbor evidence without a model."""
from copy import deepcopy
from unittest.mock import patch
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "game_first_exam/benchmarks/factorio"
sys.path[:0] = [str(HOME), str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]
import score_exam as exam
from game_first_exam.runtime.episode_evidence import seal, verify as verify_episode
from config_schema import validate_instance
from instance_schema import PROFILES_BY_TASK
from metric_rules import MATERIALS, assessment, diagnostics, sustained, throughput, trace_hash
from verify import check, rewards_for


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, allow_nan=False) + "\n", encoding="utf-8")


def sample_step(instance, units=8):
    key = instance["env_id"]
    inputs = dict.fromkeys(PROFILES_BY_TASK[key][2], 2)
    code = "print(1)"
    return {"number": 1, "accepted_s": 1, "completed_s": 2, "code": code, "code_sha256": hashlib.sha256(code.encode()).hexdigest(),
            "reward": units, "production_score": 16, "automated_production_score": 3,
            "terminated": units >= 16, "truncated": False, "error_occurred": False,
            "windows": [{"ticks": 3600, "units": n, "inputs": inputs} for n in ([units, 0] if units else [0])]}


def sample_test(key, units):
    target = PROFILES_BY_TASK[key][1]
    flow = {target: units, **MATERIALS[target]}
    return {"start": 10, "buildings": 4, "windows": [
        {"tick": 10 + 3600 * n, "intact": flow.copy(), "empty": flow.copy()} for n in range(1, 9)]}


def evidence(trial, instance, *, fault=False, units=8):
    key, initial = instance["env_id"], instance["initial_state_sha256"]
    step = sample_step(instance, units)
    steps = [] if fault else [step]
    episode = {"task": key, "control_elapsed_s": 4, "sealed": not fault, "fault": "bridge disconnected" if fault else None,
               "initial_state_sha256": initial, "steps": steps, "factory_test": sample_test(key, units)}
    won = not fault and step["terminated"]
    final = {k: instance[k] for k in ("benchmark", "env_id", "seed", "max_steps")}
    final.update(schema=instance["protocol"], finalized=True, instance_sha256=trace_hash(instance),
                 initial_state_sha256=initial, success=won, terminated=False, truncated=False,
                 steps=1, invalid_actions=0, budget_exhausted=False, elapsed_seconds=5,
                 reason="agent_finished", end_source="agent",
                 result_valid=True, error_category=None, error=None, sim_error=0, video_source="live",
                 metrics=assessment(steps, episode["factory_test"], key))
    final["return"] = 0 if fault else units
    events = [{"event": "start", "instance_sha256": final["instance_sha256"]}]
    if fault:
        final.update(result_valid=False, reason="environment_error", end_source="environment", sim_error=1,
                     success=None, error_category="environment", metrics=None,
                     error={"phase": "step", "exception": "RuntimeError"})
        events.append({"event": "environment_error", "step": 1, **final["error"], "message": episode["fault"]})
    else:
        events.append({"event": "step", "step": 1, "action": step["code_sha256"], "request_id": "fle-1",
                       "reward": units, "state_sha256": trace_hash([initial, steps])})
    events.append({"event": "final", **final})
    metrics = check(instance, final, episode, events)
    rewards = rewards_for(metrics, key, steps)
    write(trial / "artifacts/evidence/episode.json", episode)
    write(trial / "artifacts/data/final.json", final)
    (trial / "artifacts/data/episode.jsonl").write_text("".join(json.dumps(row) + "\n" for row in events))
    data = trial / "artifacts/data"
    seal(data)
    write(trial / "verifier/episode_check.json", verify_episode(data, instance))
    write(trial / "verifier/metrics.json", metrics)
    rewards.update(resource_monitor_missing=0, peak_memory_gb=0.3, limits_violation_observed=0)
    write(trial / "verifier/reward.json", rewards)
    return rewards


class ExamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.frozen = exam.frozen()
        cls.first = next(iter(cls.frozen))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        # These synthetic jobs contain no Docker monitor. Real sealed monitor
        # records and direct logs are covered by test_exam_audit and Harbor.
        self.audit = self.enterContext(patch.object(exam, "audit_complete", return_value=True))

    def job(self, label, names=None, count=1, fault=False, units=8):
        job = self.folder / label
        agent = {"name": "codex", "model_name": "sample", "kwargs": {"version": "0.167.1"}}
        tasks, entries = [], []
        for name in names or self.frozen:
            instance, digest = self.frozen[name]
            task = {"path": str(ROOT / "game_first_exam/tasks/factorio" / name), "source": "factorio"}
            tasks.append(task)
            for _ in range(count):
                trial = job / f"trial-{len(entries)}"
                lock = {"task": {**task, "name": name, "digest": digest}, "agent": agent,
                        "verifier": {"environment_mode": "separate"}}
                entries.append(lock)
                cfg = dict(agent=agent, job_id=label, trial_name=trial.name, task=task)
                write(trial / "lock.json", lock)
                write(trial / "config.json", cfg)
                rewards = evidence(trial, instance, fault=fault and len(entries) == 1, units=units)
                write(trial / "result.json", dict(id=f"{label}-{trial.name}", config=cfg, task_name=name,
                      agent_info={"name": "codex", "model_info": {"name": "sample"}}, trial_name=trial.name,
                      verifier_environment_mode="separate", verifier_result={"rewards": rewards}))
        write(job / "config.json", {"agents": [agent], "tasks": tasks, "n_samples": count})
        write(job / "lock.json", {"trials": entries})
        write(job / "result.json", {"id": label})
        return job

    def test_frozen_tasks_and_tiers(self):
        self.assertEqual(len(self.frozen), 5)
        self.assertEqual(exam.ATTEMPTS, 3)
        for name, (spec, _) in self.frozen.items():
            validate_instance(spec)
            for key in ("seed", "max_steps", "initial_state_sha256", "family"):
                bad = deepcopy(spec)
                bad[key] = 27 if key in ("seed", "max_steps") else "altered"
                with self.assertRaises(ValueError):
                    validate_instance(bad)
            with self.assertRaises(ValueError):
                validate_instance({**spec, "native": {**spec["native"], "seed": 999}})
        report = exam.score([])
        self.assertEqual(report["missing"], {name: 3 for name in self.frozen})
        self.assertEqual([v["weight"] for v in report["levels"].values()], [20, 40, 40])
        self.assertIsNone(report["score_100"])

    def test_frozen_route_clock_and_scoring_text(self):
        for name, (instance, _) in self.frozen.items():
            task = ROOT / "game_first_exam/tasks/factorio" / name
            config = json.loads((task / "environment/sim/instance.json").read_bytes())
            self.assertEqual(config, instance)
            body = (task / "instruction.md").read_text()
            direct = (task / "instructions/direct_llm.md").read_text()
            self.assertEqual(body.split("## Scoring")[1].split("## Client")[0].strip(),
                             direct.split("## Scoring")[1].split("## Feedback")[0].strip())
            self.assertIn("3600 seconds", body)
            self.assertIn("FINISH", direct)
            self.assertIn('RCB_WALL_CLOCK_S: "3600"', (task / "environment/docker-compose.yaml").read_text())
            altered = dict(instance["native"], research_sha256="0" * 64)
            with self.assertRaises(ValueError):
                validate_instance(dict(instance, native=altered))

    def test_sample_and_equal_weight_mean(self):
        sample = self.job("one", units=0)
        report = exam.score([sample])
        self.assertEqual(report["sample_100"], 0)
        self.assertIsNone(report["score_100"])
        two = self.job("two", units=8)
        three = self.job("three", units=19)
        report = exam.score([sample, two, three])
        self.assertEqual((report["graded"], report["score_100"]), (15, 50))
        self.assertIsNone(report["sample_100"])
        self.assertEqual(exam.score([self.job("full", count=3)])["score_100"], 50)

    def test_engine_fault_and_replacement(self):
        original = self.job("full", count=3, fault=True)
        report = exam.score([original])
        self.assertEqual((report["graded"], len(report["voids"]), report["missing"]), (14, 1, {self.first: 1}))
        self.assertIsNone(report["score_100"])
        replacement = self.job("replacement", [self.first])
        full = exam.score([original, replacement])
        self.assertEqual((full["graded"], full["score_100"]), (15, 50))
        with self.assertRaises(ValueError):
            exam.score([original, replacement, self.job("extra", [self.first])])

    def test_unconfirmed_fault_does_not_grant_an_extra_attempt(self):
        job = self.job("fault", [self.first], fault=True)
        self.reject(job, "artifacts/data/final.json", ["steps"], 3)
        self.reject(job, "artifacts/evidence/episode.json", ["fault"], None)
        self.reject(job, "artifacts/evidence/episode.json", ["steps"], [{}] * 65)

    def test_missing_grade_needs_an_explicit_infrastructure_cause(self):
        job = self.job("verifier", [self.first])
        trial = job / "trial-0"
        for name in ("metrics.json", "reward.json"):
            (trial / "verifier" / name).unlink()
        result = exam.read(trial / "result.json")
        result["verifier_result"] = None
        for cause in ("AgentTimeoutError", "VerifierTimeoutError"):
            result["exception_info"] = {"exception_type": cause}
            write(trial / "result.json", result)
            report = exam.score([job])
            self.assertEqual(report["graded"], 0)
            self.assertEqual(bool(report["voids"]), cause == "VerifierTimeoutError")
            self.assertEqual(bool(report["unresolved"]), cause == "AgentTimeoutError")

    def test_resource_monitor_can_void_only_a_confirmed_fault(self):
        job = self.job("monitor", [self.first], units=16)
        trial = job / "trial-0"
        result = exam.read(trial / "result.json")
        rewards = result["verifier_result"]["rewards"]
        rewards.update(infra_error=1, success_before_limits=1, success=0, resource_host_oom=1)
        write(trial / "result.json", result)
        write(trial / "verifier/reward.json", rewards)
        with self.assertRaises(ValueError):
            exam.score([job])
        write(trial / "verifier/resource_limits.json", {"verdict": "not a result: host OOM"})
        report = exam.score([job])
        self.assertEqual((report["graded"], report["voids"][0]["reason"]), (0, "resource_monitor"))

    def test_missing_evidence_cannot_be_replaced_silently(self):
        job = self.job("incomplete", [self.first])
        (job / "trial-0/artifacts/data/episode.jsonl").unlink()
        with self.assertRaisesRegex(ValueError, "invalid collected episode"):
            exam.score([job, self.job("all", count=3)])

    def test_token_disqualification_and_agent_timeout(self):
        job = self.job("end", [self.first])
        trial = job / "trial-0"
        result = exam.read(trial / "result.json")
        result["exception_info"] = {"exception_type": "AgentTimeoutError"}
        write(trial / "result.json", result)
        self.assertEqual(exam.score([job])["scores"][self.first], [50])
        write(trial / "gateway/totals.json", {"over_token_budget": True})
        self.assertEqual(exam.score([job])["scores"][self.first], [0])

    def test_unverified_trial_and_conflicting_counts_cannot_enter_ranking(self):
        job = self.job("audit", [self.first])
        self.audit.return_value = False
        result = exam.score([job])
        self.assertEqual((result["graded"], len(result["unresolved"])), (0, 1))
        cfg = exam.read(job / "config.json")
        write(job / "config.json", {**cfg, "n_attempts": 3})
        with self.assertRaisesRegex(ValueError, "sample counts"):
            exam.score([job])

    def test_missing_or_changed_timestamp(self):
        job = self.job("time", [self.first])
        for keys, value in ((["control_elapsed_s"], 6), (["steps", 0, "accepted_s"], 3600),
                            (["steps", 0, "completed_s"], 0), (["steps", 0, "completed_s"], 5)):
            self.reject(job, "artifacts/evidence/episode.json", keys, value)

    def test_changed_model_budget_and_locks(self):
        job = self.job("inputs", [self.first])
        with self.assertRaises(ValueError):
            exam.score([job, job])
        for rel, keys, value in [
                ("result.json", ["agent_info", "model_info", "name"], "other"),
                ("result.json", ["config", "agent", "override_timeout_sec"], 7200),
                ("config.json", ["timeout_multiplier"], 2),
                ("config.json", ["verifier"], {"environment_mode": "shared"}),
                ("result.json", ["config", "agent", "timeout_sec"], 100),
                ("result.json", ["config", "environment"], {"override_cpus": 5}),
                ("config.json", ["job_id"], "other"),
                ("lock.json", ["task", "digest"], "wrong"),
                ("result.json", ["verifier_environment_mode"], "shared")]:
            self.reject(job, rel, keys, value)

    def reject(self, job, rel, keys, value):
        path = job / "trial-0" / rel
        saved = path.read_bytes()
        record = json.loads(saved)
        dest = record
        for key in keys[:-1]:
            dest = dest[key]
        dest[keys[-1]] = value
        with self.subTest(file=rel, keys=keys):
            write(path, record)
            try:
                with self.assertRaises(ValueError):
                    exam.score([job])
            finally:
                path.write_bytes(saved)

    def test_inconsistent_evidence_and_forged_grades(self):
        job = self.job("evidence", [self.first])
        path = "artifacts/evidence/episode.json"
        for keys, value in [(["initial_state_sha256"], "b" * 64), (["sealed"], False),
                            (["steps", 0, "code_sha256"], "a" * 64), (["steps", 0, "reward"], 15),
                            (["steps", 0, "number"], True), (["steps", 0, "error_occurred"], 0),
                            (["steps", 0, "windows", 0, "units"], 12),
                            (["steps", 0, "windows", 0, "ticks"], 1605),
                            (["steps"], []), (["steps"], [{}] * 65)]:
            self.reject(job, path, keys, value)
        self.reject(job, "artifacts/data/final.json", ["steps"], 2)
        self.reject(job, "verifier/metrics.json", ["primary_score"], 75)
        self.reject(job, "verifier/reward.json", ["exam_score"], 75)
        self.reject(job, "result.json", ["verifier_result", "rewards", "success"], 1)
        self.reject(job, "result.json", ["verifier_result", "rewards", "infra_error"], 1)

    def test_two_factories_and_cleanup(self):
        key = "steel_plate_throughput"
        step = sample_step(self.frozen[self.first][0], 24)
        test = sample_test(key, 16)
        def points():
            return assessment([step], test, key)["exam_score"]
        self.assertEqual(points(), 100)
        for row in test["windows"][3:]:
            row["empty"]["iron-ore"] = 40
        self.assertEqual(points(), 65)
        for row in test["windows"][3:]:
            row["empty"]["steel-plate"] = 0
        self.assertEqual(points(), 30)
        for row in test["windows"][:5]:
            row["intact"]["steel-plate"] = 0
        self.assertEqual(points(), 10)
        self.assertEqual(sustained([80, 0, 0, 0, 0]), 0.2)
        self.assertEqual(sustained([15, 17, 16, 15, 17]), 1)
        self.assertEqual(sustained([12] * 5), 0.75)

    def test_missing_and_forged_final_samples(self):
        job = self.job("samples", [self.first])
        for key, value in [([], None), (["windows"], []), (["start"], -1),
                           (["windows", 4, "tick"], 17),
                           (["windows", 7, "empty", "iron-plate"], 1),
                           (["windows", 0, "intact", "steel-plate"], True),
                           (["windows", 3, "empty", "iron-ore"], -1)]:
            self.reject(job, "artifacts/evidence/episode.json", ["factory_test", *key], value)

    def test_diagnostics_do_not_score_or_mix_submissions(self):
        instance = self.frozen[self.first][0]
        first, second = sample_step(instance, 12), sample_step(instance, 16)
        first["windows"][-1]["units"] = 7
        first["windows"][0]["inputs"]["iron-plate"] = 999
        self.assertEqual(throughput([first])["peak_automatic_units"], 12)
        self.assertEqual(throughput([first, second])["peak_automatic_units"], 16)
        result = diagnostics([first, second], instance["env_id"])
        self.assertEqual(result["best_consecutive_units"], 7)
        self.assertEqual(result["intermediate_peaks"], {"iron-plate": 999})
        zero = sample_step(instance, 0)
        self.assertEqual(throughput([zero])["peak_automatic_units"], 0)
        self.assertIsNone(diagnostics([zero], instance["env_id"])["best_consecutive_units"])
        with self.assertRaises(ValueError):
            throughput([{**second, "terminated": False}])


if __name__ == "__main__":
    unittest.main()
