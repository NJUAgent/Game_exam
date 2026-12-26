"""Ranking invariants using a synthetic complete panel and the real evidence grader."""
import json
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import rank_minimetro as board
from server import digest


class Ranking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = board.panel()
        cls.copies = {}
        with tempfile.TemporaryDirectory() as root:
            for name in cls.plans:
                task = board.stage(board.task_dir(name), Path(root), "restricted",
                                   instruction_target=board.target("oracle", "coding"))
                info = tomllib.loads((task / "task.toml").read_text())["metadata"]["instruction_selection"]
                cls.copies[name] = (info, (task / "DIGEST").read_text().strip())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job = Path(tmp.name)
        complete = dict(report_status="complete", score_complete=True, evidence_complete=True)
        (self.job / "game-provenance.json").write_text(json.dumps(dict(complete, status="complete")))
        self.config = dict(schema_version=2, n_samples=1, retry={"max_retries": 0}, agents=[dict(name="oracle")])
        (self.job / "config.json").write_text(json.dumps(self.config))
        trials, tasks = [], {}
        for name, (source, i) in self.plans.items():
            info, pin = self.copies[name]
            self.assertNotEqual(source, pin)
            tasks[name] = {"instruction": info.copy()}
            path = self.job / name
            (path / "artifacts/data").mkdir(parents=True)
            lock = dict(task=dict(name=name, digest=pin), agent=dict(name="oracle"))
            (path / "lock.json").write_text(json.dumps(lock))
            score = i["seed"] + board.MAPS.index(i["family"])
            end = "agent_finished" if score else "time_limit"
            final = dict(schema=i["protocol"], finalized=True, instance_sha256=digest(i),
                         initial_state_sha256=i["initial_state_sha256"], benchmark=i["benchmark"],
                         env_id=i["env_id"], seed=i["seed"], max_steps=None, steps=400, success=bool(score),
                         elapsed_seconds=600 if not score else 30, invalid_actions=0, reason=end,
                         terminated=False, truncated=False, budget_exhausted=False, result_valid=True,
                         end_source="agent" if score else "budget", sim_error=0,
                         metrics=dict(deliveries=score, simulation_time_ms=40000))
            final["return"] = score
            (path / "artifacts/data/final.json").write_text(json.dumps(final))
            (path / "verifier").mkdir()
            rewards = {key: final[key] for key in ("steps", "return", "success", "result_valid")}
            (path / "verifier/reward.json").write_text(json.dumps(dict(rewards, primary_score=score)))
            trials.append(dict(task=name, trial=name, valid=True, digest=pin,
                               primary_score=score, steps=400, success=float(bool(score)), **{"return": score}))
        self.report = dict(complete, complete=True, trials=trials, tasks=tasks, agent="oracle", model=None,
                           require_isolation=True, harbor_version="0.31.0")
        mock = patch.object(board, "write_harbor_report", return_value=self.report)
        mock.start()
        self.addCleanup(mock.stop)

    def test_aggregate_and_competition_rank(self):
        row = board.score(self.job, self.plans)
        self.assertEqual(row["mean_deliveries"], 6)
        self.assertEqual([row[m] for m in board.MAPS], [4.5, 5.5, 6.5, 7.5])
        self.assertEqual((row["agent_finished"], row["time_limit"]), (39, 1))
        rows = board.rank([row, dict(row, agent="second"), dict(row, agent="third", mean_deliveries=5)])
        self.assertEqual([r["rank"] for r in rows], [1, 1, 3])
        with self.assertRaises(ValueError):
            board.rank([row, row])

    def test_native_harbor_omits_default_oracle(self):
        (self.job / "config.json").write_text('{"schema_version":2,"job_name":"oracle-control"}')
        self.assertEqual(board.score(self.job, self.plans)["mean_deliveries"], 6)

    def test_reject_edited_source_copies_and_extra_instructions(self):
        trial = self.report["trials"][0]
        name = trial["task"]
        info = self.report["tasks"][name]["instruction"]
        for change in (dict(exam_digest=trial["digest"]), dict(agent_type="direct_vlm"),
                       dict(extra_instructions=[{"kind": "inline"}]), dict(agent_prompt_template={"sha256": "x"})):
            with patch.dict(info, change), self.assertRaisesRegex(ValueError, "changed Exam"):
                board.score(self.job, self.plans)
        with patch.dict(trial, digest=self.plans[name][0]), self.assertRaisesRegex(ValueError, "prepared task"):
            board.score(self.job, self.plans)
        for change in (dict(evidence_complete=False), dict(require_isolation=False), dict(harbor_version="0.23.0")):
            with patch.dict(self.report, change), self.assertRaisesRegex(ValueError, "restricted Harbor"):
                board.score(self.job, self.plans)

    def test_grade_rejects_impossible_classic_clock(self):
        name = "minimetro-classic-i01-standard"
        _, instance = self.plans[name]
        final = json.loads((self.job / name / "artifacts/data/final.json").read_text())
        final.update(steps=958, terminated=True, reason="native_terminated", end_source="native",
                     success=True, metrics=dict(deliveries=20, simulation_time_ms=95784))
        final["return"] = 20
        self.assertEqual(board.grade(final, instance, board.validate_metrics)["primary_score"], 20)
        final["metrics"]["simulation_time_ms"] = 383199
        with self.assertRaisesRegex(ValueError, "impossible player clock"):
            board.grade(final, instance, board.validate_metrics)

    def test_refuse_conflicting_verifier_reward(self):
        path = self.job / self.report["trials"][0]["trial"] / "verifier/reward.json"
        rewards = json.loads(path.read_text())
        path.write_text(json.dumps(dict(rewards, primary_score=999)))
        with self.assertRaises(ValueError):
            board.score(self.job, self.plans)

    def test_refuse_incomplete_duplicate_tampered_or_changed_budget(self):
        trials = self.report["trials"]
        for bad in (trials[:-1], trials[:-1] + trials[:1]):
            self.report["trials"] = bad
            with self.assertRaises(ValueError):
                board.score(self.job, self.plans)
        self.report["trials"] = trials
        for change in (dict(valid=False), dict(digest="bad"), dict(primary_score=999),
                       dict(exception="AgentAuthenticationError")):
            with patch.dict(trials[0], change), self.assertRaises(ValueError):
                board.score(self.job, self.plans)
        for change in (dict(agent_timeout_multiplier=2), dict(n_samples=2),
                       dict(retry={"max_retries": 1}), dict(agents=[{"resume_trajectory": True}])):
            (self.job / "config.json").write_text(json.dumps(dict(self.config, **change)))
            with self.assertRaises(ValueError):
                board.score(self.job, self.plans)


if __name__ == "__main__":
    unittest.main()
