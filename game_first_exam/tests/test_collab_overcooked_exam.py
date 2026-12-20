"""Run without Docker, credentials or model calls."""
from copy import deepcopy
import hashlib
import json
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "game_first_exam/benchmarks/collab_overcooked"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HOME), str(ROOT / "shared/connection")]
import score_exam
import verify
from prepare_games import load_suite


class ExamTest(unittest.TestCase):
    def test_frozen_tasks(self):
        load_suite("collab-overcooked-exam")
        self.assertEqual(list(score_exam.QUESTIONS.values()), ["level_5"] * 5 + ["level_6"] * 5)
        expected = score_exam.CATALOG["levels"]["level_5"] + score_exam.CATALOG["levels"]["level_6"]
        self.assertEqual(score_exam.CATALOG["exam"], expected)
        self.assertEqual(len(set(expected)), 10)
        self.assertEqual([spec["env_id"] for _, spec in score_exam.frozen_tasks().values()], expected)
        directory = score_exam.TASKS / "collab-overcooked"
        self.assertEqual({p.name for p in directory.glob("*-standard")}, set(score_exam.QUESTIONS))
        self.assertEqual(score_exam.ATTEMPTS, 2)
        for row in score_exam.PLAN["tasks"]:
            task = score_exam.tc.task_dir(row["name"], score_exam.TASKS)
            self.assertEqual(score_exam.tc.digest(task), (task / "DIGEST").read_text().strip())
            spec = json.loads((task / "tests/instance.json").read_bytes())
            self.assertEqual(row["benchmark"], spec["benchmark"])
            self.assertEqual(spec, json.loads((task / "environment/sim/instance.json").read_bytes()))

    def test_kitchen_bases_match_build_inputs(self):
        from engine import base_tag
        tag = base_tag(HOME, score_exam.CATALOG["revision"])
        bases = {"environment/sim": "sim", "environment/player": "codex",
                 "environment/similarity": "role", "tests": "grader"}
        for name in score_exam.QUESTIONS:
            task = score_exam.tc.task_dir(name, score_exam.TASKS)
            for folder, target in bases.items():
                dockerfile = task / folder / "Dockerfile"
                self.assertEqual(dockerfile.read_text().splitlines()[0], f"FROM game-exam-collab-{target}:{tag}")

    def test_duplicate_or_omitted_recipe_is_rejected(self):
        orders = list(score_exam.CATALOG["exam"])
        for edited in (orders[:-1], orders[:-1] + [orders[0]]):
            with patch.dict(score_exam.CATALOG, exam=edited), self.assertRaises(ValueError):
                score_exam.frozen_tasks()

    def test_frozen_level_weights(self):
        for weights in ({"level_5": 50, "level_6": 50}, {"level_5": 60, "level_6": 40}, {"level_5": 40}):
            with patch.dict(score_exam.CATALOG, level_weights_percent=weights), self.assertRaisesRegex(
                    ValueError, "level weights"):
                score_exam.frozen_tasks()

    def test_missing_results_have_no_total(self):
        result = score_exam.score([])
        self.assertFalse(result["complete"])
        self.assertIsNone(result["score_100"])
        self.assertEqual(result["planned"], 20)
        self.assertEqual(result["per_level"], {
            "level_5": {"weight_percent": 40, "mean_score_100": None},
            "level_6": {"weight_percent": 60, "mean_score_100": None},
        })
        self.assertEqual(result["missing"], {name: score_exam.ATTEMPTS for name in score_exam.QUESTIONS})

    def test_public_limits_and_metric(self):
        for row in score_exam.PLAN["tasks"]:
            limit = {"level_5": 83, "level_6": 97}[row["family"]]
            task = score_exam.tc.task_dir(row["name"], score_exam.TASKS)
            spec = score_exam.read(task / "tests/instance.json")
            self.assertEqual(spec["native"]["delivery_step"], limit)
            self.assertEqual(spec["metric_spec"]["primary"], "exam_score")
            self.assertEqual(score_exam.tc.task_toml(task)["agent"]["timeout_sec"], 600 + 20 * limit)
            self.assertIn(f"joint kitchen step {limit}", (task / "instruction.md").read_text(encoding="utf-8"))
            self.assertNotIn("smoke", (task / "task.toml").read_text(encoding="utf-8"))

    def test_reject_mutated_native_parameters(self):
        from config_schema import validate_instance
        from game_schemas import register_schemas
        register_schemas()
        from instance_schema import opening
        for name in score_exam.QUESTIONS:
            task = score_exam.tc.task_dir(name, score_exam.TASKS)
            spec = json.loads((task / "tests/instance.json").read_bytes())
            validate_instance(spec)
            for key in ("seed", "max_steps", "initial_state_sha256", "family"):
                bad = deepcopy(spec)
                bad[key] = 27 if key in ("seed", "max_steps") else "altered"
                with self.assertRaises(ValueError):
                    validate_instance(bad)
            with self.assertRaises(ValueError):
                validate_instance({**spec, "native": {**spec["native"], "seed": 999}})
            wrong = {**spec["native"], "delivery_step": 120}
            with self.assertRaises(ValueError):
                validate_instance({**spec, "native": wrong, "initial_state_sha256": opening(wrong)})

    def test_pair_profile_preserves_options_and_rejects_another_agent(self):
        from run_pair import pair
        profile = {"agents": [{"name": "codex", "model_name": "local", "kwargs": {"a": 1}}], "n_attempts": 1}
        adjusted = pair(profile)
        self.assertEqual(adjusted["agents"][0]["import_path"], "collab_codex:PairedCodex")
        self.assertNotIn("name", adjusted["agents"][0])
        self.assertEqual(adjusted["agents"][0]["kwargs"], {"a": 1})
        self.assertEqual(profile["agents"][0]["name"], "codex")
        for agents in ([], [{"name": "oracle"}], [{"name": "codex"}] * 2):
            with self.assertRaises(ValueError):
                pair({"agents": agents})

    def test_cannot_convert_partial_kitchen_to_delivery(self):
        from metric_rules import validate_metrics
        result = {"steps": 7, "success": False, "terminated": False, "return": 0,
                  "metrics": {"delivered": 0, "kitchen_steps": 7, "oven_plate_steps": []}}
        validate_metrics(result, {"max_steps": 120})
        for update in ({"steps": 8}, {"success": True}, {"terminated": True}, {"return": 1}):
            with self.assertRaises(ValueError):
                validate_metrics({**result, **update}, {"max_steps": 120})


class ScoreTest(unittest.TestCase):
    """Exercise the real verifier and aggregator with deterministic native metric fixtures."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.tasks = score_exam.frozen_tasks()
        self.names = list(self.tasks)
        self.agent = {"model_name": "fixture", "import_path": "collab_codex:PairedCodex", "kwargs": {}}

    def save(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def job(self, job_id, names):
        job = self.root / str(job_id)
        entries = []
        for name in names:
            digest, _ = self.tasks[name]
            entry = {"agent": self.agent, "task": {"name": name, "digest": digest, "path": name},
                     "timeout_multiplier": 1.0}
            self.save(job / name / "lock.json", entry)
            entries.append(entry)
        self.save(job / "lock.json", {"trials": entries})
        self.save(job / "config.json", {"agents": [self.agent]})
        self.save(job / "result.json", {"id": str(job_id)})
        return job

    def trial(self, job, name, *, steps=None, delivered=True, cutoff=None, pc=1.0, void=False, plate=False):
        trial = job / name
        _, spec = self.tasks[name]
        order = spec["env_id"]
        limit = spec["native"]["delivery_step"]
        steps = steps or limit
        success = delivered and steps <= limit
        result = {"id": f"{job.name}-{name}", "task_name": name, "trial_name": name,
                  "config": {"job_id": job.name, "agent": self.agent, "task": {"path": name}},
                  "agent_info": {"model_info": {"name": self.agent["model_name"]}},
                  "verifier": {"finished_at": "done"}}
        if void:
            result["verifier_result"] = {"rewards": {"infra_error": 1, "success": 0}}
            self.save(trial / "result.json", result)
            return trial
        data = trial / "artifacts/data"
        evidence = trial / "artifacts/evidence"
        output = trial / "verifier"
        output.mkdir()
        if cutoff:
            evidence.mkdir(parents=True)
            (evidence / "cutoff").write_text(cutoff)
            result["exception_info"] = {"exception_type": "AgentTimeoutError"}
        log = evidence / "raw/gpt-4o" / order / "experiment_1.json"
        ticks = list(range(steps))
        raw = {"total_timestamp": ticks, "total_order_finished": [order] if delivered else [],
               "total_score": 20 * delivered, "total_action_list": [[], []],
               "content": [{"timestamp": t, "order_list": [order], "actions": ["wait(1)"] * 2} for t in ticks]}
        if plate:
            raw["total_action_list"][0].append({"timestamp": steps - 2, "action": "put_obj_in_utensil(oven0)"})
        self.save(log, raw)
        final = {k: spec[k] for k in ("benchmark", "env_id", "seed", "max_steps", "initial_state_sha256")}
        reason, source = ("native_terminated", "native") if delivered else (
            ("step_limit", "budget") if steps == 120 else ("agent_finished", "agent"))
        identity = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        final.update(schema=spec["protocol"], instance_sha256=identity, steps=steps,
                     terminated=delivered, truncated=False, budget_exhausted=steps == 120,
                     reason=reason, end_source=source, sim_error=0, finalized=True, result_valid=True,
                     invalid_actions=0, elapsed_seconds=123, success=delivered,
                     metrics={"delivered": int(delivered), "kitchen_steps": steps,
                              "oven_plate_steps": [steps - 2] if plate else []})
        final["return"] = raw["total_score"]
        self.save(data / "final.json", final)
        (data / "native.sha256").write_text(hashlib.sha256(log.read_bytes()).hexdigest())
        native = {"SR": int(success), "PC": pc, "native_PC": 0.93 if plate else pc, "IC": 0.5, "RC": 1}
        def report(match):
            per_role = {role: {"mean_f1": match} for role in ("agent_0", "agent_1")}
            return {order: {"average": {"similarity_and_redundancy": per_role},
                            "task_metrics": {"success_rate": int(success)},
                            "statistic": {"initiate_collaboration": 0.5, "respond_collaboration": 1}}}

        self.save(output / "evaluation_result.json", report(native["native_PC"]))
        if plate:
            self.save(output / "adjusted/evaluation_result.json", report(pc))
        with patch.dict("os.environ", MODEL="gpt-4o"), patch.object(verify, "native_grade", return_value=native):
            verify.verify(spec, final, evidence, data, output)
        result["verifier_result"] = {"rewards": score_exam.read(output / "reward.json")}
        self.save(trial / "result.json", result)
        return trial

    def test_deadlines_and_valid_late_delivery_for_every_order(self):
        for i, name in enumerate(self.names):
            limit = self.tasks[name][1]["native"]["delivery_step"]
            for late in (0, 1):
                with self.subTest(name=name, late=late):
                    job = self.job(f"{i}-{late}", [name])
                    trial = self.trial(job, name, steps=limit + late, pc=0.5)
                    rw = score_exam.read(trial / "verifier/reward.json")
                    self.assertEqual((rw["delivered"], rw["late"], rw["success"]), (1, late, 1 - late))
                    self.assertEqual(rw["exam_score"], 15 if late else 85)
                    result = score_exam.score([job])
                    self.assertEqual(result["graded"], 1)
                    self.assertEqual(result["per_task"][name]["late_rate"], late)

    def test_timeout_and_horizon_keep_partial_points(self):
        for i, name in enumerate(self.names):
            job = self.job(i, [name])
            cutoff = "time_limit" if i % 2 else None
            self.trial(job, name, steps=15 if cutoff else 120, delivered=False, cutoff=cutoff, pc=0.5)
            row = score_exam.score([job])["per_task"][name]
            self.assertEqual(row["mean_score_100"], 15)
            self.assertEqual(row["undelivered_rate"], 1)
            self.assertEqual(row["timeouts"], i % 2)

    def test_oven_state_and_separate_raw_score(self):
        from adapter import oven_plated
        name = self.names[0]
        order = self.tasks[name][1]["env_id"]
        food = SimpleNamespace(catagory="with_dish", name=order)
        state = SimpleNamespace(players=[SimpleNamespace(held_object=food)],
                                ml_actions=["put_obj_in_utensil(oven0)"])
        self.assertTrue(oven_plated("dish", state, order))
        self.assertFalse(oven_plated("pea", state, order))
        self.assertFalse(oven_plated("dish", state, "other"))
        food.catagory = "ingredient"
        self.assertFalse(oven_plated("dish", state, order))
        job = self.job(0, [name])
        trial = self.trial(job, name, plate=True)
        row = score_exam.score([job])["per_task"][name]
        self.assertEqual((row["oven_corrections"], row["mean_score_100"]), (1, 100))
        self.assertAlmostEqual(row["mean_native_score_100"], 97.9)
        from game_reports import summarize_trial, aggregate
        item = summarize_trial(trial / "result.json")
        hash_, spec = self.tasks[name]
        aggregate([item], {name: dict(spec, digest=hash_)})
        self.assertEqual((item["primary_metric"], item["primary_score"]), ("exam_score", 100))
        self.save(trial / "verifier/adjusted/evaluation_result.json", {})
        with self.assertRaises(ValueError):
            score_exam.score([job])

    def test_each_level_contributes_its_weight(self):
        for level, weight in (("level_5", 40), ("level_6", 60)):
            with self.subTest(level=level):
                jobs = [self.job(f"{level}-{n}", self.names) for n in range(score_exam.ATTEMPTS)]
                for job in jobs:
                    for name in self.names:
                        if score_exam.QUESTIONS[name] == level:
                            self.trial(job, name)
                        else:
                            self.trial(job, name, steps=120, delivered=False, pc=0)
                result = score_exam.score(jobs)
                self.assertEqual(result["score_100"], weight)
                self.assertEqual(result["per_level"][level]["mean_score_100"], 100)
                for row in result["per_task"].values():
                    self.assertEqual(row["weight_percent"], 8 if row["level"] == "level_5" else 12)

    def test_complete_schedule_one_infra_replacement_and_no_extra_valid_trial(self):
        jobs = []
        for n in range(score_exam.ATTEMPTS):
            job = self.job(n, self.names)
            jobs.append(job)
            for idx, name in enumerate(self.names):
                self.trial(job, name, void=n == idx == 0)
        result = score_exam.score(jobs)
        self.assertEqual((result["graded"], result["score_100"]), (19, None))
        self.assertIsNone(result["per_level"]["level_5"]["mean_score_100"])
        self.assertEqual(result["per_level"]["level_6"]["mean_score_100"], 100)
        name = self.names[0]
        extra = self.job(score_exam.ATTEMPTS, [name])
        self.trial(extra, name, steps=self.tasks[name][1]["native"]["delivery_step"] + 1, pc=0.5)
        result = score_exam.score(jobs + [extra])
        self.assertTrue(result["complete"])
        self.assertEqual((result["graded"], result["score_100"]), (20, 96.6))
        self.assertEqual(result["per_level"]["level_5"]["mean_score_100"], 91.5)
        self.assertAlmostEqual(result["per_task"][name]["mean_score_100"], 100 - 85 / score_exam.ATTEMPTS, places=5)
        self.assertEqual(result["per_task"][self.names[-1]]["mean_score_100"], 100)
        self.assertEqual(result["replacements"][0]["replaces"], result["voids"][0]["trial_id"])
        self.assertEqual(result["replacements"][0]["job_id"], str(score_exam.ATTEMPTS))
        self.assertEqual(result["per_task"][name]["invalid"], 1)
        extra2 = self.job(score_exam.ATTEMPTS + 1, [name])
        self.trial(extra2, name)
        with self.assertRaisesRegex(ValueError, "more valid"):
            score_exam.score(jobs + [extra, extra2])
        with self.assertRaisesRegex(ValueError, "only be used once"):
            score_exam.score([extra, extra])

    def test_reject_incomplete_mixed_and_inconsistent_records(self):
        name = self.names[0]
        job = self.job(0, [name])
        trial = self.trial(job, name)
        for filename in ("artifacts/data/final.json", "artifacts/data/native.sha256",
                         "verifier/reward.json", "verifier/metrics.json", "verifier/final.json",
                         "verifier/evaluation_result.json"):
            path = trial / filename
            original = path.read_bytes()
            path.write_text("{}")
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                score_exam.score([job])
            path.write_bytes(original)
        path = trial / "result.json"
        original = score_exam.read(path)
        for keypath, value in [(("config", "timeout_multiplier"), 2), (("config", "agent", "override_timeout_sec"), 10),
                              (("agent_info", "model_info", "name"), "mixed"),
                              (("config", "agent", "model_name"), "mixed"), (("config", "job_id"), "other"),
                              (("verifier_result", "rewards", "PC"), 0.2),
                              (("verifier_result", "rewards", "exam_score"), 1)]:
            bad = deepcopy(original)
            parent = bad
            for key in keypath[:-1]:
                parent = parent[key]
            parent[keypath[-1]] = value
            self.save(path, bad)
            with self.subTest(keypath=keypath), self.assertRaises(ValueError):
                score_exam.score([job])
        self.save(path, original)
        log = next(trial.rglob("experiment_*.json"))
        self.save(log, {"total_timestamp": [0]})
        (trial / "artifacts/data/native.sha256").write_text(hashlib.sha256(log.read_bytes()).hexdigest())
        with self.assertRaises(ValueError):
            score_exam.score([job])


if __name__ == "__main__":
    unittest.main()
