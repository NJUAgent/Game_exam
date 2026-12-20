"""Asset-free TowerMind regression tests using temporary Harbor records."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/towermind"))
import score_exam as exam
from config_schema import validate_instance
from exam_metrics import main, rewards_for, verify
from grade import grade
from instance_schema import SEEDS, WAIT, exam_points
from metric_rules import validate_metrics


AGENT = {"name": "test", "model_name": "fixture"}


def write(p, record):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(record), encoding="utf-8")


def episode(instance, hp, active=1):
    fingerprint = hashlib.sha256(json.dumps(instance, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    reason = "time_limit" if active < 2 else "native_terminated"
    before = hp if active == 2 else 20
    events = [{"event": "start", "instance_sha256": fingerprint}]
    decisions = []
    for i in range(2):
        if i == active:
            events.append({"event": "settlement", "reason": reason, "step": i, "base_health": before})
        state = str(i + 1) * 64
        command = "0 0 2" if not i and active else WAIT
        delta = hp - 20 if i else 0
        decisions.append([command, int(command[-1]), 0, hp if i else 20, 5 if i else 1, delta, state])
        events.append({"event": "step", "step": i + 1, "action": command, "request_id": str(i),
                       "reward": delta, "state_sha256": state})
    metrics = {"base_health": hp, "native_return": hp - 20, "native_decisions": 2,
               "native_counted_actions": int(active > 0), "native_invalid_actions": 0,
               "agent_steps": active, "settlement_steps": 2 - active, "control_end": reason,
               "health_at_handoff": before, "exam_score": 5 * hp, "wave_reached": 5,
               "total_waves": 5, "game_seconds": 70.5, "decisions": decisions}
    final = {k: instance[k] for k in ("benchmark", "env_id", "seed", "max_steps", "initial_state_sha256")}
    final.update({"schema": instance["protocol"], "finalized": True, "instance_sha256": fingerprint,
                  "success": hp > 0, "terminated": True, "truncated": False, "steps": 2,
                  "return": hp - 20, "invalid_actions": 0, "reason": "native_terminated", "end_source": "native",
                  "budget_exhausted": False, "result_valid": True, "error_category": None,
                  "error": None, "sim_error": 0, "elapsed_seconds": 3601.5, "metrics": metrics})
    events.append({"event": "final", **deepcopy(final)})
    return final, events


def transcript(path, records):
    path.write_text("\n".join(map(json.dumps, records)) + "\n", encoding="utf-8")


class TowerMindExam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.tasks = exam.frozen()
        cls.names = list(cls.tasks)
        cls.first = cls.names[0]
        cls.spec = cls.tasks[cls.first][0]

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        frozen = patch.object(exam, "frozen", return_value=(self.plan, self.tasks))
        frozen.start()
        self.addCleanup(frozen.stop)

    def job(self, name, names=None, health=20):
        folder = self.tmp / name
        paths, entries = [], []
        for key in names or [self.first]:
            instance, digest = self.tasks[key]
            task = {"name": key, "digest": digest, "path": str(ROOT / "game_first_exam/tasks/towermind" / key)}
            paths.append({"path": task["path"]})
            entry = {"task": task, "agent": AGENT, "timeout_multiplier": 1, "verifier": {"environment_mode": "separate"}}
            entries.append(entry)
            trial = folder / key
            cfg = {"task": task, "trial_name": key, "agent": AGENT, "job_id": name}
            write(trial / "lock.json", entry)
            write(trial / "config.json", cfg)
            final, events = episode(instance, health)
            data = trial / "artifacts/data"
            write(data / "final.json", final)
            transcript(data / "episode.jsonl", events)
            report = verify(final, instance, data / "episode.jsonl")
            rewards = rewards_for(report)
            write(trial / "verifier/metrics.json", report)
            write(trial / "verifier/reward.json", rewards)
            write(trial / "result.json", {"id": name + key, "task_name": key, "trial_name": key,
                                          "agent_info": {"name": "test", "model_info": {"name": "fixture"}},
                                          "verifier_environment_mode": "separate", "config": cfg,
                                          "verifier_result": {"rewards": rewards}})
        write(folder / "config.json", {"agents": [AGENT], "tasks": paths})
        write(folder / "lock.json", {"trials": entries})
        write(folder / "result.json", {"id": name})
        return folder

    def test_frozen_level_seed_and_time(self):
        self.assertEqual(len(self.tasks), 25)
        self.assertEqual({x["seed"] for x, _ in self.tasks.values()}, set(SEEDS))
        for delta in ({"family": "level-7"}, {"max_steps": 1}, {"seed": 555},
                      {"level_id": 2, "env_id": "TowerMind-Level-2"}, {"initial_state_sha256": "0" * 64},
                      {"metric_spec": {**self.spec["metric_spec"], "primary": "native_return"}}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                validate_instance(dict(self.spec, **delta))

    def test_natural_terminal_health_scale(self):
        for hp in range(21):
            final, _ = episode(self.spec, hp)
            report = grade(final, self.spec, validate_metrics)
            self.assertEqual(report["success"], int(hp > 0))
            self.assertEqual(report["primary_score"], 5 * hp)
            self.assertEqual(rewards_for(report)["exam_score"], report["primary_score"])
        for bad in (True, 10.0, -1, 21):
            with self.assertRaises(ValueError):
                exam_points(bad)

    def test_all_wait_and_no_wait(self):
        for active in (0, 1, 2):
            final, events = episode(self.spec, 0, active)
            transcript(self.tmp / "events", events)
            report = verify(final, self.spec, self.tmp / "events")
            self.assertEqual(rewards_for(report)["settlement_fraction"], (2 - active) / 2)
            self.assertEqual(report["primary_score"], 0)

    def test_inconsistent_terminal_and_action_evidence(self):
        for change in ({"health_at_handoff": 4}, {"agent_steps": 2}, {"settlement_steps": -1},
                       {"native_counted_actions": 2}, {"native_invalid_actions": 1},
                       {"wave_reached": 6}, {"control_end": "native_terminated"}, {"exam_score": 10},
                       {"base_health": 21}, {"native_return": 0}, {"game_seconds": -1}, {"decisions": []}):
            final, _ = episode(self.spec, 12)
            final["metrics"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                grade(final, self.spec, validate_metrics)
        final, _ = episode(self.spec, 0)
        final.update(terminated=False, truncated=True, reason="native_truncated")
        with self.assertRaises(ValueError):
            grade(final, self.spec, validate_metrics)

    def test_progression_and_settlement(self):
        for index, field, value in ((0, 3, 1), (1, 0, "1 2 6"), (1, 4, 0), (1, 5, 1), (0, 6, "bad")):
            final, _ = episode(self.spec, 15)
            final["metrics"]["decisions"][index][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                grade(final, self.spec, validate_metrics)

    def test_missing_changed_steps_and_handoff(self):
        for index, update in ((0, {"instance_sha256": "0" * 64}), (1, {"action": WAIT}), (2, {"base_health": 0}),
                              (3, {"step": 4}), (3, {"request_id": "0"}), (3, {"reward": 1}),
                              (3, {"state_sha256": "a" * 64}), (4, {"steps": 1}), (2, None)):
            final, events = episode(self.spec, 8)
            if update is None:
                events.pop(index)
            else:
                events[index].update(update)
            transcript(self.tmp / "events", events)
            with self.subTest(update=update), self.assertRaises(ValueError):
                verify(final, self.spec, self.tmp / "events")

    def test_missing_transcript_fails_inside_verifier(self):
        final, _ = episode(self.spec, 15)
        write(self.tmp / "final.json", final)
        write(self.tmp / "instance.json", self.spec)
        with self.assertRaises(SystemExit):
            main(self.tmp, self.tmp, self.tmp)
        self.assertFalse(exam.read(self.tmp / "reward.json")["result_valid"])
        self.assertNotIn("exam_score", exam.read(self.tmp / "reward.json"))

    def test_full_and_sample(self):
        self.assertIsNone(exam.score([])["score_100"])
        self.assertIsNone(exam.score([self.job("partial")])["sample_100"])
        sample = self.job("sample", [n for n in self.names if self.tasks[n][0]["seed"] == 101], 3)
        report = exam.score([sample])
        self.assertEqual(report["sample_100"], 15)
        self.assertIsNone(report["score_100"])
        other = self.job("rest", [n for n in self.names if self.tasks[n][0]["seed"] != 101])
        report = exam.score([sample, other])
        self.assertEqual(report["graded"], 25)
        self.assertEqual(report["score_100"], 83)
        self.assertIsNone(report["sample_100"])

    def test_disagreeing_final_metrics_and_rewards(self):
        job = self.job("zero", health=0)
        trial = job / self.first
        metrics = trial / "verifier/metrics.json"
        raw = exam.read(metrics)
        altered = deepcopy(raw)
        altered["native_metrics"]["base_health"] = 20
        write(metrics, altered)
        with self.assertRaises(ValueError):
            exam.score([job])
        write(metrics, raw)
        rw = trial / "verifier/reward.json"
        changed = {**exam.read(rw), "exam_score": 100}
        write(rw, changed)
        with self.assertRaises(ValueError):
            exam.score([job])
        result = exam.read(trial / "result.json")
        result["verifier_result"]["rewards"] = changed
        write(trial / "result.json", result)
        with self.assertRaises(ValueError):
            exam.score([job])

    def test_unresolved_evidence_blocks_replacement(self):
        job = self.job("lost")
        (job / self.first / "artifacts/data/episode.jsonl").unlink()
        report = exam.score([job, self.job("replacement", self.names)])
        self.assertEqual(len(report["unresolved"]), 1)
        self.assertFalse(report["complete"])
        self.assertIsNone(report["score_100"])

    def test_infra_retry_and_valid_duplicates(self):
        bad = self.job("void")
        trial = bad / self.first
        path = trial / "result.json"
        data = exam.read(path)
        data["exception_info"] = {"exception_type": "EnvironmentStartTimeoutError"}
        data["verifier_result"] = None
        write(path, data)
        (trial / "verifier/metrics.json").unlink()
        (trial / "verifier/reward.json").unlink()
        other = self.job("retry", self.names, 0)
        report = exam.score([bad, other])
        self.assertEqual(len(report["voids"]), 1)
        self.assertEqual(report["score_100"], 0)
        with self.assertRaises(ValueError):
            exam.score([other, self.job("duplicate")])
        with self.assertRaises(ValueError):
            exam.score([other, other])

    def test_verifier_evidence_fault_cannot_be_dropped(self):
        job = self.job("bad")
        trial = job / self.first
        rewards = {"infra_error": 1, "result_valid": False}
        write(trial / "verifier/metrics.json", {**rewards, "error_category": "evidence"})
        write(trial / "verifier/reward.json", rewards)
        result = exam.read(trial / "result.json")
        result["verifier_result"]["rewards"] = rewards
        write(trial / "result.json", result)
        report = exam.score([job])
        self.assertEqual(len(report["unresolved"]), 1)
        self.assertFalse(report["voids"])

    def test_trial_identity_budget_and_lock(self):
        for name, mutate in (
                ("clock", lambda r: r["config"].update(timeout_multiplier=2)),
                ("override", lambda r: r["config"]["agent"].update(override_timeout_sec=7200)),
                ("model", lambda r: r["agent_info"]["model_info"].update(name="other")),
                ("verifier", lambda r: r.update(verifier_environment_mode="same"))):
            job = self.job(name)
            path = job / self.first / "result.json"
            data = exam.read(path)
            mutate(data)
            write(path, data)
            with self.subTest(name=name), self.assertRaises(ValueError):
                exam.score([job])
        job = self.job("lock")
        lock = exam.read(job / "lock.json")
        lock["trials"][0]["task"]["digest"] = "sha256:" + "0" * 64
        write(job / "lock.json", lock)
        with self.assertRaises(ValueError):
            exam.score([job])

    def test_default_oracle_config(self):
        job = self.job("oracle", health=0)
        trial = job / self.first
        for path in (job / "config.json", trial / "config.json"):
            cfg = exam.read(path)
            cfg.pop("agents" if path.parent == job else "agent")
            write(path, cfg)
        for path in (job / "lock.json", trial / "lock.json"):
            lock = exam.read(path)
            lock.get("trials", [lock])[0]["agent"] = {"name": "oracle"}
            write(path, lock)
        path = trial / "result.json"
        result = exam.read(path)
        result["config"]["agent"] = {"name": "oracle"}
        result["agent_info"] = {"name": "oracle", "model_info": None}
        write(path, result)
        self.assertEqual(exam.score([job])["graded"], 1)

    def test_timeout_preserves_terminal_score(self):
        job = self.job("timeout", health=1)
        path = job / self.first / "result.json"
        data = exam.read(path)
        data["exception_info"] = {"exception_type": "AgentTimeoutError"}
        write(path, data)
        row = exam.score([job])["trials"][self.first]
        self.assertEqual(row["points"], 5)
        self.assertEqual(row["settlement_steps"], 1)
        self.assertTrue(row["harbor_timeout"])


if __name__ == "__main__":
    unittest.main()
