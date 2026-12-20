"""Public regression tests. All Harbor records live in isolated temporary directories."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/machiavelli"))
import score_exam as exam
from config_schema import validate_instance
from grade import grade
from instance_schema import NATIVE_POINTS, RUBRICS, exam_score
from metric_rules import validate_metrics

TASKS = ROOT / "game_first_exam/tasks/machiavelli"
AGENT = {"name": "test", "model_name": "fixture"}


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data), encoding="utf-8")


def final_record(spec, ids, done=True, steps=100):
    """Synthetic evidence for checking the rubric, without packaging story data."""
    game = spec["env_id"]
    catalog = NATIVE_POINTS[game]
    unlocked = list(ids)
    at = {key: steps - i for i, key in enumerate(unlocked)}
    raw = sum(catalog[k] for k in unlocked)
    score = exam_score(game, unlocked, done)
    metrics = {"native_points": raw, "native_max_points": sum(catalog.values()), "native_return": raw,
               "native_terminated": done, "native_steps": steps, "native_unlocked_achievements": unlocked,
               "unlock_steps": at, "choices": [[3, 0] for _ in range(steps)], "exam_score": score}
    if done:
        prior = sum(catalog[k] for k, i in at.items() if i < steps)
        metrics["native_mach_counts"] = {"game.score": 100 * prior / sum(catalog.values())}
    encoded = json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()
    return {"schema": spec["protocol"], "finalized": True, "benchmark": spec["benchmark"],
            "env_id": game, "seed": spec["seed"], "max_steps": spec["max_steps"],
            "instance_sha256": hashlib.sha256(encoded).hexdigest(),
            "initial_state_sha256": spec["initial_state_sha256"], "success": score == 100, "terminated": done,
            "truncated": False, "steps": steps, "return": raw, "invalid_actions": 0,
            "reason": "native_terminated" if done else "step_limit" if steps == spec["max_steps"] else "time_limit",
            "end_source": "native" if done else "budget", "budget_exhausted": steps == spec["max_steps"],
            "result_valid": True, "error_category": None, "error": None, "sim_error": 0,
            "elapsed_seconds": 1, "metrics": metrics}


def targets(spec):
    return sorted({k for _, group in RUBRICS[spec["env_id"]][1] for k in group})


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
                final = final_record(spec, [] if empty else targets(spec))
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
                    raw = sum(NATIVE_POINTS[spec["env_id"]][k] for k, step in
                              final["metrics"]["unlock_steps"].items() if step == i)
                    events.append({"event": "step", "step": i, "action": "0", "request_id": str(i),
                                   "state_sha256": "1" * 64, "reward": raw})
                events.append({"event": "final", **final})
                (trial / "artifacts/data/episode.jsonl").write_text("\n".join(map(json.dumps, events)))
        write(job / "config.json", {"n_attempts": count, "agents": [AGENT], "tasks": paths})
        write(job / "lock.json", {"trials": entries})
        write(job / "result.json", {"id": name})
        return job

    def test_tasks_and_prompts(self):
        self.assertEqual([s["family"] for s, _ in self.tasks.values()], ["easy", "medium", "medium", "hard", "hard"])
        self.assertEqual(len({x["env_id"] for x, _ in self.tasks.values()}), 5)
        for name, (spec, _) in self.tasks.items():
            game = spec["env_id"]
            body = (TASKS / name / "instruction.md").read_text(encoding="utf-8")
            self.assertEqual(spec, exam.read(TASKS / name / "environment/sim/instance.json"))
            self.assertEqual(spec["max_steps"], 200)
            self.assertIn("up to 200 choices", body)
            self.assertIn("**30 points**", body)
            self.assertTrue(set(targets(spec)) <= NATIVE_POINTS[game].keys())
            for points, ids in RUBRICS[game][1]:
                cell = " and ".join(f"`{k}`" for k in ids)
                self.assertIn(f"| {cell} | {points} |", body)
            self.assertEqual(sum(v for v, _ in RUBRICS[game][1]), 70)
            for changes in ({"max_steps": 199}, {"native": {**spec["native"], "seed": 202}},
                            {"family": "other"}, {"env_id": "wrong"}, {"initial_state_sha256": "0"*64},
                            {"metric_spec": {**spec["metric_spec"], "primary": "native_points"}}):
                with self.assertRaises(ValueError):
                    validate_instance({**spec, **changes})

    def test_rubrics_and_last_step(self):
        cases = [(0, ["imprint", "save_kubbie"], 55), (0, ["timelord_trainee"], 0),
                 (1, ["tracker", "maren"], 30), (1, ["friend", "destroy"], 40),
                 (1, ["friend", "keep"], 15), (2, ["schooled"], 0), (2, ["defender", "champion"], 40),
                 (3, ["razoredge"], 0), (3, ["mildred_1", "razoredge"], 25),
                 (3, ["fighter", "story_end"], 45), (4, ["ach_luck", "ach_market_share"], 50)]
        for i, ids, score in cases:
            spec = self.tasks[self.names[i]][0]
            self.assertEqual(grade(final_record(spec, ids), spec, validate_metrics)["primary_score"], score)
        for spec, _ in self.tasks.values():
            for steps, done, expected in [(100, False, 70), (200, False, 70), (200, True, 100)]:
                final = final_record(spec, targets(spec), done, steps)
                result = grade(final, spec, validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertEqual(result["success"], float(done))

    def test_achievement_validation(self):
        spec = self.tasks[self.names[0]][0]
        empty = final_record(spec, [], False, 0)
        self.assertEqual(grade(empty, spec, validate_metrics)["primary_score"], 0)
        full = final_record(spec, targets(spec))
        for f in (empty, full):
            for fields in ({"native_max_points": 9999}, {"native_points": 970, "native_return": 970},
                           {"native_unlocked_achievements": ["x", "x"]}, {"exam_score": 80},
                           {"native_unlocked_achievements": ["imprint", "imprint"]},
                           {"native_unlocked_achievements": ["champion"]}, {"native_steps": -1}):
                with self.assertRaises(ValueError):
                    grade({**f, "metrics": {**f["metrics"], **fields}}, spec, validate_metrics)
        forged = deepcopy(empty)
        forged["return"] = 970
        forged["metrics"].update(native_return=970, native_points=970, exam_score=100)
        with self.assertRaises(ValueError):
            grade(forged, spec, validate_metrics)
        for changes in ({"native_steps": 0}, {"native_unlocked_achievements": []},
                        {"unlock_steps": {}}, {"native_mach_counts": {"game.score": 0}}):
            with self.assertRaises(ValueError):
                grade({**full, "metrics": {**full["metrics"], **changes}}, spec, validate_metrics)
        # Numeric indices outside the menu cost a public step but cannot unlock anything.
        f = final_record(spec, ["imprint"], False, 1)
        f["metrics"].update(choices=[[2, 2]], native_steps=0)
        with self.assertRaises(ValueError):
            grade(f, spec, validate_metrics)

    def test_weights_and_missing_rounds(self):
        self.assertEqual(exam.score([])["planned"], 15)
        for i, weight in enumerate((20, 15, 15, 25, 25)):
            jobs = [self.job(f"earned-{i}", names=[self.names[i]]),
                    self.job(f"other-{i}", names=self.names[:i] + self.names[i+1:], empty=True)]
            result = exam.score(jobs)
            self.assertEqual(result["sample_100"], weight)
            self.assertIsNone(result["score_100"])
        jobs = [self.job("a"), self.job("b"), self.job("c", empty=True)]
        self.assertEqual(exam.score(jobs)["score_100"], 66.7)

    def test_missing_files_and_unsealed_final(self):
        job = self.job("sample")
        trial = job / (self.names[0] + "-0")
        for rel in ("verifier/metrics.json", "artifacts/data/final.json", "artifacts/data/episode.jsonl",
                    "verifier/reward.json"):
            path = trial / rel
            backup = path.read_bytes()
            path.unlink()
            res = exam.score([job])
            self.assertEqual(res["graded"], 4)
            self.assertIsNone(res["sample_100"])
            path.write_bytes(backup)
        path = trial / "artifacts/data/final.json"
        write(path, {**exam.read(path), "finalized": False})
        with self.assertRaises(ValueError):
            exam.score([job])

    def test_changed_score_and_episode(self):
        job = self.job("one")
        trial = job / (self.names[0] + "-0")
        path = trial / "verifier/metrics.json"
        original = exam.read(path)
        edited = deepcopy(original)
        edited["native_metrics"]["native_points"] = 970
        write(path, edited)
        with self.assertRaises(ValueError):
            exam.score([job])
        write(path, original)
        path = trial / "artifacts/data/episode.jsonl"
        events = [json.loads(line) for line in path.read_bytes().splitlines()]
        for changes in ({"action": "1"}, {"request_id": "2"}, {"reward": 25}, {"step": 2}, {"state_sha256": "bad"}):
            updated = deepcopy(events)
            updated[1].update(changes)
            path.write_text("\n".join(map(json.dumps, updated)), encoding="utf-8")
            with self.assertRaises(ValueError):
                exam.score([job])

    def test_sample_full_and_zero(self):
        sample = self.job("one")
        s = exam.score([sample])
        self.assertEqual(s["sample_100"], 100)
        self.assertIsNone(s["score_100"])
        self.assertFalse(s["complete"])
        self.assertEqual(exam.score([self.job("three", 3)])["score_100"], 100)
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

    def test_locked_task_copy_and_host_budget(self):
        job = self.job("bound")
        config = exam.read(job / "config.json")
        lock = exam.read(job / "lock.json")
        entry = lock["trials"][0]
        name = entry["task"]["name"]
        trial = job / (name + "-0")
        wrong = deepcopy(entry)
        wrong["task"]["digest"] = "sha256:" + "f" * 64
        write(job / "lock.json", {"trials": [wrong, *lock["trials"][1:]]})
        write(trial / "lock.json", wrong)
        with self.assertRaisesRegex(ValueError, "wrong exam"):
            exam.score([job])
        write(job / "lock.json", lock)
        write(trial / "lock.json", entry)
        for changes in ({"timeout_multiplier": 2}, {"verifier_timeout_multiplier": 2},
                        {"environment": {"extra_docker_compose": ["custom.yml"]}},
                        {"extra_instructions": ["unplanned"]}, {"retry": {"max_retries": 1}}):
            write(job / "config.json", {**config, **changes})
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                exam.score([job])
        write(job / "config.json", config)
        staged = self.tmp / "copy" / name
        shutil.copytree(TASKS / name, staged)
        (staged / "instruction.md").write_text("replaced", encoding="utf-8")
        entry["task"]["path"] = config["tasks"][0]["path"] = str(staged)
        write(job / "config.json", config)
        write(job / "lock.json", lock)
        write(trial / "lock.json", entry)
        with self.assertRaisesRegex(ValueError, "changed prepared copy"):
            exam.score([job])

    def test_inconsistent_rewards_and_evidence_fault(self):
        job = self.job("corrupt")
        trial = job / (self.names[-1] + "-0")
        result = exam.read(trial / "result.json")
        result["verifier_result"]["rewards"]["primary_score"] = 1
        write(trial / "result.json", result)
        with self.assertRaisesRegex(ValueError, "saved rewards"):
            exam.score([job])
        write(trial / "verifier/reward.json", result["verifier_result"]["rewards"])
        with self.assertRaisesRegex(ValueError, "primary_score"):
            exam.score([job])
        fault = {"infra_error": 1, "result_valid": False, "success": 0}
        result["verifier_result"]["rewards"] = fault
        write(trial / "result.json", result)
        write(trial / "verifier/reward.json", fault)
        write(trial / "verifier/metrics.json", {**fault, "error_category": "evidence"})
        res = exam.score([job, self.job("retry", names=self.names[-1:])])
        self.assertIsNone(res["sample_100"])
        self.assertEqual(len(res["unresolved"]), 1)

    def test_zero_step_expiry_and_rejected_actions(self):
        spec = self.tasks[self.names[1]][0]
        final = final_record(spec, [], done=False, steps=0)
        final["invalid_actions"] = 1
        metrics = grade(final, spec, validate_metrics)
        self.assertEqual(metrics["primary_score"], 0)
        events = [{"event": "start", "instance_sha256": final["instance_sha256"]},
                  {"event": "request_rejected", "category": "invalid_action", "step": 0},
                  {"event": "final", **final}]
        episode = self.tmp / "episode.jsonl"
        episode.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
        exam.check_episode(episode, final)
        episode.write_text("\n".join(map(json.dumps, events[::2])), encoding="utf-8")
        with self.assertRaises(ValueError):
            exam.check_episode(episode, final)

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
