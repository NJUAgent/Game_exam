"""Local regression tests for frozen Opus Magnum scoring. No model, assets download or Docker."""
import hashlib
import json
import runpy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/opus_magnum"))
import score_exam as exam
from config_schema import validate_instance


def digest(instance):
    return hashlib.sha256(json.dumps(instance, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class ExamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.instances, cls.digests = exam.frozen_tasks()
        cls.names = list(cls.instances)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def job(self, label, indices=range(4), wins=(0,)):
        job = self.base / label
        agent = {"name": "codex", "model_name": "synthetic"}
        entries = []
        save(job / "result.json", {"id": label})
        for k in indices:
            name = self.names[k]
            instance = self.instances[name]
            entry = {"task": {"name": name, "digest": self.digests[name]}, "agent": agent}
            entries.append(entry)
            trial = job / name
            save(trial / "lock.json", entry)
            win = k in wins
            metrics = {"solved": int(win), "completion_score": 100 * int(win),
                       **{key: 1 if win else None for key in ("cost", "area", "cycles", "instructions")}}
            final = {field: instance[field] for field in
                     ("benchmark", "env_id", "seed", "max_steps", "initial_state_sha256")}
            final.update({"schema": instance["protocol"], "instance_sha256": digest(instance),
                          "finalized": True, "success": win, "terminated": win, "truncated": False,
                          "steps": 1, "return": int(win), "invalid_actions": 0, "budget_exhausted": False,
                          "reason": "native_terminated" if win else "agent_finished",
                          "end_source": "native" if win else "agent", "result_valid": True,
                          "error_category": None, "error": None, "sim_error": 0,
                          "elapsed_seconds": 10.0, "metrics": metrics})
            report = exam.grade(final, instance, exam.validate_metrics)
            rewards = {k: v for k, v in report.items() if isinstance(v, (float, int))}
            save(trial / "artifacts/data/final.json", final)
            save(trial / "verifier/metrics.json", report)
            save(trial / "verifier/reward.json", rewards)
            save(trial / "result.json", {"id": f"{label}-{k}", "task_name": name,
                 "config": {"agent": agent, "job_id": label}, "verifier_result": {"rewards": rewards}})
        save(job / "lock.json", {"trials": entries})
        return job

    def output_cutoff(self, job, index=3):
        trial = job / self.names[index]
        event = {"type": "turn.failed", "error": {
            "message": "Incomplete response returned, reason: max_output_tokens"}}
        save(trial / "agent/codex.txt", event)
        result = read(trial / "result.json")
        result["exception_info"] = {"exception_type": "NonZeroAgentExitCodeError",
                                    "exception_message": "Codex exited\n" + json.dumps(event) + "\nstderr: None"}
        save(trial / "result.json", result)
        return trial

    def test_output_cutoff_counts_sealed_result_and_cannot_be_replaced(self):
        from game_reports import summarize_trial
        jobs = [self.job(x) for x in ("a", "b", "c")]
        fail = self.output_cutoff(jobs[0])
        win = self.output_cutoff(jobs[0], 0)
        result = exam.score(jobs)
        self.assertEqual(result["score_100"], 25)
        self.assertEqual(result["voids"], [])
        self.assertEqual(result["puzzles"]["Weave"]["graded"], 3)
        self.assertEqual(sorted(x["solved"] for x in result["output_limits"]), [0, 1])
        self.assertEqual(summarize_trial(fail / "result.json")["outcome_class"], "output_limit")
        self.assertEqual(summarize_trial(win / "result.json")["status"], "success")
        with self.assertRaisesRegex(ValueError, "more than three"):
            exam.score(jobs + [self.job("extra", indices=[3], wins=[3])])

    def test_output_cutoff_requires_terminal_evidence_and_matching_edition(self):
        from write_task_results import output_limit_reached
        job = self.job("a", indices=[3])
        trial = self.output_cutoff(job)
        r = read(trial / "result.json")
        self.assertTrue(output_limit_reached(trial, r))
        for event in ({"type": "turn.completed"},
                      {"type": "turn.failed", "error": {"message": "429 max_output_tokens"}},
                      {"type": "item.completed", "item": {"type": "error", "message": "max_output_tokens"}}):
            self.output_cutoff(job)
            with (trial / "agent/codex.txt").open("a", encoding="utf-8") as out:
                out.write("\n" + json.dumps(event) + "\n")
            self.assertFalse(output_limit_reached(trial, r))
        self.output_cutoff(job)
        r["exception_info"]["exception_message"] = "max_output_tokens"
        self.assertFalse(output_limit_reached(trial, r))
        lock = read(trial / "lock.json")
        lock["task"]["digest"] = "another edition"
        save(trial / "lock.json", lock)
        self.assertFalse(output_limit_reached(trial, read(trial / "result.json")))

    def test_infrastructure_takes_precedence_over_cutoff(self):
        job = self.job("a", indices=[3])
        trial = self.output_cutoff(job)
        path = trial / "result.json"
        r = read(path)
        rewards = r["verifier_result"]["rewards"]
        for flag in ("infra_error", "grader_error"):
            rewards[flag] = 1
            save(path, r)
            save(trial / "verifier/reward.json", rewards)
            self.assertEqual(len(exam.score([job])["voids"]), 1)
            rewards[flag] = 0
        rewards.pop("grader_error")
        save(path, r)
        save(trial / "verifier/reward.json", rewards)
        save(trial / "gateway/totals.json", {"failures_in_a_row": 1})
        self.assertEqual(len(exam.score([job])["voids"]), 1)
        save(trial / "gateway/totals.json", {})
        (trial / "artifacts/data/final.json").unlink()
        self.assertEqual(len(exam.score([job])["unresolved"]), 1)
        r.pop("verifier_result")
        save(path, r)
        self.assertEqual(len(exam.score([job])["unresolved"]), 1)

    def test_local_simulator_and_versioned_monitor(self):
        for name in self.names:
            task = ROOT / "game_first_exam/tasks/opus-magnum" / name
            agent = (task / "environment/Dockerfile").read_text()
            self.assertIn("gcc libc6-dev make", agent)
            self.assertIn("COPY --from=game-exam-omsim:7f2f447 /usr/local/bin/omsim ", agent)
            self.assertNotIn("adapter.py", agent)
            self.assertNotIn(".solution", agent)
            self.assertNotIn(".puzzle", agent)
            self.assertIn("monitor-0.5.3@sha256:", (task / "environment/docker-compose.yaml").read_text())
            self.assertIn("monitor-0.5.3@sha256:", (task / "tests/Dockerfile").read_text())

    def test_existing_task_does_not_opt_into_output_cutoffs(self):
        import task_conventions as tc
        from write_task_results import classify
        job = self.job("a", indices=[3])
        trial = self.output_cutoff(job)
        result = read(trial / "result.json")
        task = tc.task_dir("minihack-room-i01-standard")
        result["task_name"] = task.name
        save(trial / "lock.json", {"task": {"name": task.name, "digest": tc.digest(task)}})
        status, _, _ = classify(trial, result, result["verifier_result"]["rewards"])
        self.assertEqual(status, "not_a_result")

    def test_monitor_checks_only_selected_releases(self):
        import task_conventions as tc
        monitor = runpy.run_path(str(ROOT / "ci_checks/check-monitor.py"))
        inject = monitor["inject"]
        old = str(tc.task_dir("minihack-room-i01-standard"))
        new = str(tc.task_dir(self.names[0]))
        with patch.object(inject, "registry_contents_problems", return_value=[]) as registry, \
                patch("subprocess.run") as run:
            run.return_value.returncode = 0
            for tasks, expected in [([old], [inject.LEGACY_IMAGE]), ([new], [inject.IMAGE]),
                                    ([old, new, new], [inject.LEGACY_IMAGE, inject.IMAGE])]:
                registry.reset_mock()
                self.assertEqual(monitor["main"](["--tier", "advisory", *tasks]), 0)
                self.assertEqual([call.args[0] for call in registry.call_args_list], expected)
            registry.reset_mock()
            with patch.object(inject, "verify_image", return_value=[]) as docker:
                self.assertEqual(monitor["main"](["--tier", "advisory", "--docker", new]), 0)
                docker.assert_called_once_with(inject.IMAGE)
                registry.assert_not_called()

    def test_schedule_and_puzzles(self):
        from instance_schema import EXAM_PUZZLES
        expected = ["Elbow", "Conversion", "Triage", "Weave"]
        self.assertEqual([x["env_id"] for x in self.instances.values()], expected)
        self.assertEqual(set(EXAM_PUZZLES), set(expected))
        folder = ROOT / "game_first_exam/benchmarks/opus_magnum/puzzles"
        self.assertEqual({p.stem for p in folder.glob("*.puzzle")}, set(expected))
        for puzzle in expected:
            data = (folder / (puzzle + ".puzzle")).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), EXAM_PUZZLES[puzzle][0])
        self.assertEqual(exam.score([])["planned"], 12)
        instance = self.instances[self.names[0]]
        with self.assertRaises(ValueError):
            validate_instance({**instance, "env_id": "unknown"})
        with self.assertRaises(ValueError):
            validate_instance({**instance, "native": {**instance["native"], "puzzle_sha256": "0" * 64}})

    def test_data_image_contains_exactly_the_frozen_puzzles(self):
        import build_assets

        def inspect_build(args, check):
            self.assertTrue(check)
            self.assertEqual(args[-2], build_assets.TAG)
            inputs = Path(args[-1]) / "inputs"
            self.assertEqual({p.name for p in inputs.iterdir()}, {n + ".puzzle" for n in self.names})
            for name, instance in self.instances.items():
                payload = (inputs / (name + ".puzzle")).read_bytes()
                self.assertEqual(hashlib.sha256(payload).hexdigest(), instance["native"]["puzzle_sha256"])
                task = ROOT / "game_first_exam/tasks/opus-magnum" / name
                self.assertIn(f"COPY --from={build_assets.TAG} /{name}.puzzle /srv/input.puzzle",
                              (task / "environment/sim/Dockerfile").read_text())

        with patch.object(build_assets.subprocess, "run", side_effect=inspect_build) as build:
            build_assets.build()
            build.assert_called_once()

    def test_primary_score_is_on_the_100_point_scale(self):
        from adapter import Adapter
        job = self.job("scores", indices=[0, 2])
        for index, solved in ((0, 1), (2, 0)):
            trial = job / self.names[index]
            instance = self.instances[self.names[index]]
            puzzle = ROOT / "game_first_exam/benchmarks/opus_magnum/puzzles" / (instance["env_id"] + ".puzzle")
            (trial / "input.puzzle").write_bytes(puzzle.read_bytes())
            adapter = Adapter(instance, trial)
            final = read(trial / "artifacts/data/final.json")
            adapter.result = dict(final["metrics"], solved=bool(solved))
            self.assertEqual(adapter.metrics(), final["metrics"])
            report = exam.grade(final, instance, exam.validate_metrics)
            self.assertEqual(report["primary_metric"], "completion_score")
            self.assertEqual(report["primary_score"], 100 * solved)
            self.assertEqual(report["success"], solved)
            self.assertEqual(report["return"], solved)
            for wrong in (1, 50, 100 - 100 * solved):
                final["metrics"]["completion_score"] = wrong
                with self.assertRaises(ValueError):
                    exam.grade(final, instance, exam.validate_metrics)

    def test_weights_and_diagnostic_levels(self):
        jobs = [self.job("a"), self.job("b"), self.job("c", wins=(0, 1, 3))]
        r = exam.score(jobs)
        self.assertEqual(r["score_100"], 41.7)
        self.assertEqual(r["graded"], 12)
        self.assertEqual(r["levels"]["O1"], {"wins": 3, "graded": 3, "success_rate": 1})
        self.assertEqual(r["levels"]["O2"], {"wins": 1, "graded": 3, "success_rate": 1/3})
        self.assertEqual(r["levels"]["O3"]["success_rate"], 1/6)
        self.assertEqual(r["puzzles"]["Weave"]["success_rate"], 1/3)
        self.assertEqual(r["families"]["multi-output"]["success_rate"], 2/9)

    def test_partial_coverage(self):
        r = exam.score([self.job("only", indices=[0, 1])])
        self.assertIsNone(r["score_100"])
        self.assertIsNone(r["levels"]["O3"]["success_rate"])
        self.assertEqual(r["levels"]["O2"]["success_rate"], 0)
        self.assertEqual(r["missing"][self.names[1]], 2)

    def test_endpoints(self):
        for wins, expected in ((range(4), 100), ((), 0), ((0,), 25), ((1,), 25), ((2,), 25), ((3,), 25)):
            with self.subTest(expected=expected):
                jobs = [self.job(x, wins=wins) for x in ("a", "b", "c")]
                self.assertEqual(exam.score(jobs)["score_100"], expected)

    def test_missing_result_cannot_be_silently_replaced(self):
        jobs = [self.job(x) for x in ("a", "b", "c")]
        (jobs[0] / self.names[2] / "result.json").unlink()
        r = exam.score(jobs + [self.job("extra", indices=[2], wins=[2])])
        self.assertIsNone(r["score_100"])
        self.assertEqual(len(r["unresolved"]), 1)

    def test_reward_must_match_regraded_verdict(self):
        job = self.job("a")
        trial = job / self.names[2]
        result = read(trial / "result.json")
        rewards = result["verifier_result"]["rewards"]
        rewards["success"] = 1
        save(trial / "result.json", result)
        save(trial / "verifier/reward.json", rewards)
        with self.assertRaisesRegex(ValueError, "inconsistent reward"):
            exam.score([job])

    def test_swapped_or_absent_evidence(self):
        jobs = [self.job(x) for x in ("a", "b", "c")]
        self.assertEqual(exam.score(jobs)["score_100"], 25)
        for file in ("verifier/metrics.json", "artifacts/data/final.json", "verifier/reward.json"):
            with self.subTest(file=file):
                a, b = (jobs[0] / self.names[k] / file for k in (0, 2))
                first, second = a.read_bytes(), b.read_bytes()
                a.write_bytes(second)
                b.write_bytes(first)
                with self.assertRaises(ValueError):
                    exam.score(jobs)
                a.write_bytes(first)
                b.unlink()
                missing = exam.score(jobs)
                self.assertIsNone(missing["score_100"])
                self.assertEqual(len(missing["unresolved"]), 1)
                b.write_bytes(second)

    def test_void_and_replacement_but_no_fourth_result(self):
        jobs = [self.job(x) for x in ("a", "b", "c")]
        retry = self.job("retry", indices=[2], wins=[2])
        with self.assertRaises(ValueError):
            exam.score(jobs + [retry])
        trial = jobs[0] / self.names[2]
        result = read(trial / "result.json")
        result["exception_info"] = {"exception_type": "AgentTimeoutError"}
        save(trial / "result.json", result)
        self.assertEqual(exam.score(jobs)["graded"], 12)
        result["verifier_result"]["rewards"]["infra_error"] = 1
        save(trial / "result.json", result)
        save(trial / "verifier/reward.json", result["verifier_result"]["rewards"])
        self.assertEqual(exam.score(jobs)["graded"], 11)
        r = exam.score(jobs + [retry])
        self.assertEqual(len(r["voids"]), 1)
        self.assertTrue(r["complete"])
        self.assertEqual(r["puzzles"]["Triage"]["wins"], 1)

    def test_mismatched_identity_and_duplicate(self):
        job = self.job("a")
        with self.assertRaises(ValueError):
            exam.score([job, job])
        path = job / self.names[1] / "result.json"
        for change in ("duplicate", "model", "job", "budget", "reward"):
            with self.subTest(change=change):
                result = read(path)
                if change == "duplicate":
                    result["id"] = "a-0"
                elif change == "model":
                    result["config"]["agent"]["model_name"] = "other"
                elif change == "job":
                    result["config"]["job_id"] = "b"
                elif change == "budget":
                    result["config"]["agent"]["override_timeout_sec"] = 3600
                else:
                    rewards = result["verifier_result"]["rewards"]
                    rewards["success"] = 1 - rewards["success"]
                save(path, result)
                with self.assertRaises(ValueError):
                    exam.score([job])
                self.job("a")
        lock = read(job / "lock.json")
        lock["trials"][0]["task"]["digest"] = "wrong"
        save(job / "lock.json", lock)
        with self.assertRaises(ValueError):
            exam.score([job])


if __name__ == "__main__":
    unittest.main()
