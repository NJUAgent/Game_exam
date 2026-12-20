"""Run without Docker, credentials or model calls."""
import hashlib
import json
import tempfile
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "game_first_exam/benchmarks/openttd_bench"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HOME)]
import score_exam
from prepare_games import load_suite


class ExamTest(unittest.TestCase):
    def test_frozen_tasks(self):
        plan, _ = load_suite(score_exam.SUITE)
        self.assertEqual(plan, score_exam.PLAN)
        self.assertEqual(len(score_exam.PLAN["tasks"]), 13)
        self.assertEqual(score_exam.ATTEMPTS, 1)
        for row in score_exam.PLAN["tasks"]:
            task = score_exam.tc.task_dir(row["name"])
            self.assertEqual(score_exam.tc.digest(task), (task / "DIGEST").read_text().strip())
            spec = json.loads((task / "tests/instance.json").read_bytes())
            self.assertEqual(row["benchmark"], spec["benchmark"])
            self.assertEqual(spec, json.loads((task / "environment/sim/instance.json").read_bytes()))

    def test_native_groups_and_openings(self):
        from config_schema import validate_instance
        from game_schemas import load_schema

        self.assertEqual(score_exam.WEIGHTS, {"O1": 10, "O2": 45, "O3": 45})
        _, plans = load_suite(score_exam.SUITE)
        seeds = {"O1": [], "O2": [], "O3": []}
        for _, config, spec in plans.values():
            group = spec["family"]
            native = spec["native"]
            self.assertEqual(native["protocol"], "openttd-bench/company-api")
            self.assertEqual(native["slot"], len(seeds[group]) + 1)
            self.assertEqual(config["agent"]["timeout_sec"], 1200 if group == "O1" else 2400)
            self.assertEqual(config["verifier"]["collect"][-1]["timeout_sec"], 2100 if group == "O1" else 2700)
            self.assertIsNone(spec["max_steps"])
            self.assertEqual(native["source_commit"], load_schema("openttd_bench").SOURCE_COMMIT)
            seeds[group].append(spec["seed"])
            for changes in ({"seed": 42}, {"initial_state_sha256": "a" * 64}, {"max_steps": 1},
                            {"native": dict(native, slot=0)}, {"native": dict(native, town_sha256="0" * 64)}):
                with self.assertRaises(ValueError):
                    validate_instance({**spec, **changes})
        self.assertEqual(seeds, {"O1": [101] * 3, "O2": [2002, 2004, 2007, 2020, 2022],
                                 "O3": [2001, 2008, 2011, 2012, 2015]})

    def test_smoke_profile_and_survey_placeholders_cannot_enter_exam(self):
        from config_schema import validate_instance
        from game_schemas import load_schema

        schema = load_schema("openttd_bench")
        probe = score_exam.read(ROOT / "game_first_exam/tests/fixtures/openttd_bench-instance.json")
        schema.validate(probe)
        with self.assertRaises(ValueError):
            validate_instance(probe)
        for instance in self.instances[3:]:
            native = instance["native"]
            for overrides in ({"seed": 0, "town_sha256": None}, {"town_sha256": "a" * 64},
                              {"slot": native["slot"] % 5 + 1}):
                with self.assertRaises(ValueError):
                    schema.validate(dict(native, **overrides))

    def test_collection_cannot_be_submitted_by_the_company(self):
        from http.client import HTTPConnection
        from http.server import HTTPServer
        from threading import Thread
        from unittest.mock import Mock, patch

        # Static CI has no video codec dependencies. Exercise the actual HTTP
        # handler without constructing an engine or starting a recorder.
        with patch.dict(sys.modules, {"recording": Mock()}):
            from service import Status
            with HTTPServer(("127.0.0.1", 0), Status) as server:
                server.game = Mock()
                server.timeout = 3
                worker = Thread(target=server.handle_request)
                worker.start()
                client = HTTPConnection(*server.server_address, timeout=3)
                try:
                    client.request("POST", "/submit", '{"action":"settle","expected_step":0,"request_id":"collect"}')
                    self.assertEqual(client.getresponse().status, 405)
                finally:
                    client.close()
                    worker.join()
                server.game.submit.assert_not_called()

    def test_missing_results_have_no_total(self):
        result = score_exam.score([])
        self.assertFalse(result["complete"])
        self.assertIsNone(result["score_100"])
        self.assertEqual(result["planned"], 13 * 1)
        self.assertEqual(result["missing"], {name: 1 for name in score_exam.QUESTIONS})

    def test_instructions_and_clock(self):
        from control_clock import remaining, session_start
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            # Two independent shells under the same CLI, long after installation.
            for pid, name, parent, ticks in [(7, "codex", 1, 125000), (8, "shell", 7, 125100),
                                               (9, "new (shell)", 7, 137000)]:
                p = proc / str(pid)
                p.mkdir()
                (p / "stat").write_text(f"{pid} ({name}) S {parent} " + "0 " * 17 + str(ticks))
            self.assertEqual(remaining(2400, session_start(8, proc), 100, 1252), 2398)
            self.assertEqual(remaining(2400, session_start(9, proc), 100, 1370), 2280)
            self.assertEqual(remaining(1200, session_start(9, proc), 100, 3000), 0)
            self.assertIsNone(remaining(1200, session_start(1, proc), 100, 1252))
        for name, family in score_exam.QUESTIONS.items():
            path = score_exam.tc.task_dir(name)
            prompt = (path / "instruction.md").read_text()
            self.assertIn("All towns count" if family == "O1" else "Ties earn no points", prompt)
            self.assertIn("ottd-time", prompt)
            self.assertNotIn("robot models", prompt)
            docker = (path / "environment/Dockerfile").read_text()
            self.assertIn(f"OTTD_CONTROL_SECONDS={1200 if family == 'O1' else 2400}", docker)
            self.assertNotIn("OPENTTD_API_TOKEN", docker)
            self.assertIn("OPENTTD_API_TOKEN: company-zero", (path / "environment/docker-compose.yaml").read_text())

    def test_rank_ties_and_losses(self):
        instance = self.instances[3]
        for profits, points, place in [
            ([0] * 4, 0, 4), ([-1, -2, -3, -4], 40, 1),
            ([3000000] * 4, 60, 4), ([3000000, 3000001, 3000002, 3000003], 60, 4),
            ([3000000, 1, 2, 3], 100, 1), ([1000000, 1000000, 0, 2000000], 100 / 3, 3),
        ]:
            with self.subTest(profits=profits):
                metrics, evidence = self.native(instance, profits, points, place)
                parts = score_exam.breakdown(instance, evidence, metrics)
                self.assertAlmostEqual(parts["rank_points"] + parts["profit_points"], points)
                self.assertEqual(parts["rank"], place)

    @classmethod
    def setUpClass(cls):
        cls.frozen = score_exam.frozen_tasks()
        cls.names = list(cls.frozen)
        cls.instances = [instance for _, instance in cls.frozen.values()]

    @staticmethod
    def native(instance, profits, score, place=4):
        one = instance["family"] == "O1"
        year = 1952 if one else 1960
        metrics = {"exam_score": score, "success": int(score == 100), "operating_profit": profits[0],
                   "final_year": year, "horizon_reached": 1, "company": 0}
        companies = {str(i): {"operating_profit": p} for i, p in enumerate(profits)}
        if one:
            companies["0"]["cargo_delivered"] = {"PASS": 3000}
            metrics["value/ratio_to_target:cargo_delivered_pass"] = 3000
        else:
            metrics.update({"value/rank:place": place, "value/ratio_to_target:operating_profit": profits[0]})
        period = {"horizon_year": year, "date": {"year": year, "month": 1, "day": 1}}
        return metrics, [instance["native"], dict(period, status="reached"),
                         dict(period, companies=companies, accounting_snapshot={"fresh": True})]

    @staticmethod
    def save(path, value):
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(json.dumps(value))

    def job(self, root, ident, names, *, void=None, pending=None, model="fixture"):
        from grade import grade
        job = root / ident
        agent = {"name": "codex", "model_name": model}
        self.save(job / "config.json", {"agents": [agent]})
        self.save(job / "result.json", {"id": ident})
        locks = []
        for name in names:
            digest, instance = self.frozen[name]
            task = {"name": name, "type": "local", "path": str(score_exam.tc.task_dir(name)), "digest": digest}
            entry = {"task": task, "agent": agent}
            locks.append(entry)
            if name == pending:
                continue
            trial = job / name
            self.save(trial / "lock.json", entry)
            result = {"id": ident + name, "task_name": name, "trial_name": name,
                      "config": dict(entry, job_id=ident), "agent_info": {"model_info": {"name": model}},
                      "agent_setup": {"started_at": "2026-01-01T00:00:00Z", "finished_at": "2026-01-01T00:21:10Z"},
                      "agent_execution": {"started_at": "2026-01-01T00:21:10Z", "finished_at": "2026-01-01T00:36:10Z"},
                      "verifier": {"started_at": "2026-01-01T00:38:00Z", "finished_at": "2026-01-01T00:38:02Z"}}
            if name == void:
                rewards = {"success": 0, "result_valid": 0, "infra_error": 1}
            else:
                one = instance["family"] == "O1"
                metrics, evidence = self.native(instance, [0] if one else [0] * 4, 100 if one else 0)
                encoded = json.dumps(instance, sort_keys=True, separators=(",", ":")).encode()
                final = {k: instance[k] for k in ("benchmark", "env_id", "seed", "max_steps", "initial_state_sha256")}
                final.update({"instance_sha256": hashlib.sha256(encoded).hexdigest(), "schema": instance["protocol"],
                              "finalized": True, "terminated": True, "truncated": False, "budget_exhausted": False,
                              "steps": 1, "invalid_actions": 0, "result_valid": True, "return": metrics["exam_score"],
                              "elapsed_seconds": 85, "reason": "native_terminated", "end_source": "native",
                              "sim_error": 0, "success": one, "metrics": metrics})
                self.save(trial / "artifacts/data/final.json", final)
                self.save(trial / "artifacts/evidence/final.json", evidence)
                self.save(trial / "artifacts/evidence/towns.json", {"sha256": instance["initial_state_sha256"]})
                self.save(trial / "verifier/metrics.json", grade(final, instance, lambda *_: None))
                rewards = dict(metrics, result_valid=1, infra_error=0, steps=1, primary_score=metrics["exam_score"])
            self.save(trial / "verifier/reward.json", rewards)
            self.save(trial / "result.json", dict(result, verifier_result={"rewards": rewards}))
        self.save(job / "lock.json", {"trials": locks})
        return job

    def test_replacement_and_unresolved_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = self.names[4]
            original = self.job(root, "first", self.names, void=name)
            replacement = self.job(root, "retry", [name])
            result = score_exam.score([original])
            self.assertEqual(result["graded"], 12)
            self.assertEqual(result["missing"], {name: 1})
            self.assertIsNone(result["score_100"])
            result = score_exam.score([original, replacement])
            self.assertEqual(result["score_100"], 10.0)
            self.assertEqual(result["replacements"][0]["replaces"], [result["voids"][0]["trial_id"]])
            self.assertEqual(result["families"]["O1"]["success_rate"], 1)
            self.assertEqual(result["families"]["O3"]["success_rate"], 0)
            self.assertEqual(result["questions"][name]["result"]["rank"], 4)
            pending = self.job(root, "pending", self.names, pending=name)
            result = score_exam.score([pending, replacement])
            self.assertIsNone(result["score_100"])
            self.assertEqual(result["pending"], [{"task": name, "job_id": "pending"}])
            with self.assertRaisesRegex(ValueError, "after a valid"):
                score_exam.score([replacement, self.job(root, "extra", [name])])
            with self.assertRaisesRegex(ValueError, "once"):
                score_exam.score([original, original])
            with self.assertRaisesRegex(ValueError, "Different models"):
                score_exam.score([original, self.job(root, "other", [name], model="different")])

    def test_public_report_distinguishes_weights_and_clocks(self):
        from game_reports import write_report
        from game_runtime import report_code_metadata
        with tempfile.TemporaryDirectory() as tmp:
            job = self.job(Path(tmp), "complete", self.names)
            records = {name: dict({k: spec[k] for k in ("family", "benchmark", "seed", "metric_spec")}, digest=digest)
                       for name, (digest, spec) in self.frozen.items()}
            snapshot = {"tasks": records, "suite": "rail", "agent": "codex", "model": "fixture",
                        "report_code_sha256": report_code_metadata()}
            self.assertIn(str((HOME / "score_exam.py").relative_to(ROOT)), snapshot["report_code_sha256"])
            report = write_report(job, snapshot)
            group = report["benchmarks"]["openttd_bench"]
            self.assertAlmostEqual(group["mean_primary_score"], 300 / 13)
            self.assertAlmostEqual(group["macro_primary_score"], 100 / 3)
            self.assertEqual(group["exam_score_100"], 10.0)
            self.assertIn("**10.0**", (job / "REPORT.md").read_text())
            row = report["trials"][0]
            self.assertEqual([row[k] for k in ("agent_setup_seconds", "elapsed_seconds", "control_seconds",
                                               "settlement_seconds", "verifier_seconds")], [1270, 900, 900, 85, 2])

    def test_timeout_keeps_score_and_budget_failure_uses_slot(self):
        with tempfile.TemporaryDirectory() as tmp:
            name = self.names[0]
            job = self.job(Path(tmp), "timeout", [name])
            result_path = job / name / "result.json"
            result = score_exam.read(result_path)
            result["exception_info"] = {"exception_type": "AgentTimeoutError"}
            self.save(result_path, result)
            report = score_exam.score([job])
            row = report["questions"][name]["result"]
            self.assertTrue(row["timed_out"])
            self.assertEqual(row["score_100"], 100)
            self.assertIsNone(report["score_100"])
            self.save(job / name / "gateway/totals.json", {"over_token_budget": True})
            report = score_exam.score([job])
            row = report["questions"][name]["result"]
            self.assertTrue(row["disqualified"])
            self.assertEqual(row["score_100"], 0)
            self.assertFalse(row["success"])
            self.assertEqual(report["graded"], 1)
            self.assertFalse(report["voids"])

    def test_conflicting_records_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            name = self.names[3]
            for i, (path, change) in enumerate([
                ("verifier/reward.json", lambda v: v.update(exam_score=27)),
                ("verifier/metrics.json", lambda v: v.update(primary_score=27)),
                ("artifacts/evidence/towns.json", lambda v: v.update(sha256="wrong")),
                ("artifacts/evidence/final.json", lambda v: v[1].update(status="blocked")),
                ("artifacts/evidence/final.json", lambda v: v[2]["companies"]["0"].update(operating_profit=1)),
                ("artifacts/data/final.json", lambda v: v.update(steps=2)),
                ("result.json", lambda v: v["config"].update(timeout_multiplier=2)),
                ("result.json", lambda v: v["verifier_result"]["rewards"].update(infra_error=1)),
                ("result.json", lambda v: v["agent_info"]["model_info"].update(name="other")),
            ]):
                with self.subTest(path=path):
                    job = self.job(Path(tmp), str(i), [name])
                    record = job / name / path
                    value = score_exam.read(record)
                    change(value)
                    self.save(record, value)
                    with self.assertRaisesRegex(ValueError, "conflicting evidence"):
                        score_exam.score([job])


if __name__ == "__main__":
    unittest.main()
