"""Scored trials must still pass the public audit when rankings are generated."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT)]
import task_conventions as tc
from benchmark_tools.exam_audit import audit_complete
from game_runtime import frozen_instance_metadata
from images.monitor.rcb_monitor import rcb_limits


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value) + "\n", encoding="utf-8")


class ExamAuditTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        trial = self.trial = Path(tmp.name) / "trial"
        task = tc.task_dir("minihack-room-i01-standard")
        instance = json.loads((task / "tests/instance.json").read_bytes())
        limits = json.loads((task / "tests/rcb_limits.json").read_bytes())
        self.report = trial.parent / "game-report/summary.json"
        write(trial / "lock.json", {"task": {"name": task.name, "digest": tc.digest(task)}})
        native = {instance["metric_spec"]["primary"]: 0}
        rewards = dict(primary_score=0, success=0, steps=1, result_valid=1,
                       resource_monitor_missing=0, resource_enforced=0)
        write(trial / "result.json", {"task_name": task.name, "verifier_result": {"rewards": rewards}})
        write(trial / "artifacts/data/final.json", {
            "instance_sha256": frozen_instance_metadata(instance)["instance_sha256"],
            "steps": 1, "success": False, "metrics": native})
        write(trial / "verifier/reward.json", rewards)
        self.metrics = trial / "verifier/metrics.json"
        write(self.metrics, {"primary_score": 0, "steps": 1, "native_metrics": native})
        monitor = trial / "artifacts/var/rcb-monitor"
        sample = {"t": 100.0, "scope": {"pids": 2}}
        write(monitor / "samples.jsonl", sample)
        write(monitor / "summary.json", dict(format=rcb_limits.FORMAT, scope_seen=True,
              n_samples=1, enforce=0, sealed=True, limits=limits))
        write(trial / "verifier/resource_limits.json", {
            "enforced": 0, "monitor": {"n_samples": 1}, "record_problems": [],
            "peaks": rcb_limits.peaks([sample])})
        write(self.report, {"trials": [{"trial": trial.name, "task": task.name,
                                       "evidence_complete": True, "score_valid": True}]})
        self.assertTrue(audit_complete(trial), "a valid zero must count")

    def test_missing_monitor_decision(self):
        (self.trial / "verifier/resource_limits.json").unlink()
        self.assertFalse(audit_complete(self.trial))

    def test_missing_monitor_sample(self):
        (self.trial / "artifacts/var/rcb-monitor/samples.jsonl").unlink()
        self.assertFalse(audit_complete(self.trial))

    def test_missing_independent_reward(self):
        (self.trial / "verifier/reward.json").unlink()
        self.assertFalse(audit_complete(self.trial))

    def test_bad_metric_despite_unchanged_harbor_reward_and_cached_report(self):
        original = json.loads(self.metrics.read_bytes())
        for bad in (float("nan"), float("inf"), -float("inf"), 1, None, False):
            with self.subTest(bad=bad):
                write(self.metrics, dict(original, primary_score=bad))
                self.assertFalse(audit_complete(self.trial))

    def test_reported_gap_is_not_overridden(self):
        report = json.loads(self.report.read_bytes())
        report["trials"][0]["evidence_complete"] = False
        write(self.report, report)
        self.assertFalse(audit_complete(self.trial))


if __name__ == "__main__":
    unittest.main()
