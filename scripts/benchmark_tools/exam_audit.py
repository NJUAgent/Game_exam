"""Recheck the evidence for one scored attempt before including it in an exam."""
import json
import math
from pathlib import Path

import task_conventions as tc
from game_conditions import report_record
from game_reports import summarize_trial
from game_runtime import frozen_instance_metadata
from images.monitor.rcb_monitor import rcb_limits


def _read(path):
    return json.loads(path.read_bytes())


def _monitor_matches(trial, task):
    """Require both the verifier's decision and the original sealed monitor record."""
    limits = _read(task / "tests/rcb_limits.json")
    saved = _read(trial / "verifier/resource_limits.json")
    directory = trial / "artifacts/var/rcb-monitor"
    summary, samples, events = rcb_limits.load_record(str(directory))
    if rcb_limits.record_problems(summary, samples, events, limits):
        return False
    return (summary.get("limits") == limits
            and summary.get("enforce") == saved.get("enforced")
            and saved.get("monitor", {}).get("n_samples") == len(samples)
            and saved.get("peaks") == rcb_limits.peaks(samples))


def audit_complete(trial):
    """A past report can veto a trial. It cannot substitute for current evidence."""
    trial = Path(trial)
    try:
        ref = _read(trial / "lock.json")["task"]
        from benchmark_tools.exam_binding import trusted_task
        with trusted_task(ref) as task:
            if not _monitor_matches(trial, task):
                return False
            instance = _read(task / "tests/instance.json")
            record = report_record(instance, tc.mode_of(task), ref["digest"])
        record["instance_sha256"] = frozen_instance_metadata(instance)["instance_sha256"]
        metrics = _read(trial / "verifier/metrics.json")
        primary = metrics.get("primary_score")
        if type(primary) not in (float, int) or not math.isfinite(primary):
            return False

        report = trial.parent / "game-report/summary.json"
        if report.is_file():
            snapshot = _read(report)
            rows = snapshot.get("trials")
            if rows is None and snapshot.get("evidence_complete") is False:
                return False
            if rows is not None:
                matches = [row for row in rows if row["trial"] == trial.name]
                if len(matches) != 1 or matches[0].get("evidence_complete") is not True:
                    return False
                row = matches[0]
                if row.get("task") != ref["name"] or row.get("evidence_gaps") or row.get("score_valid") is not True:
                    return False

        path = trial / "result.json"
        row = summarize_trial(path, record=record, require_output="trial_uri" in _read(path))
        if row.get("direct_execution") not in (None, "verified"):
            return False
        return row["score_valid"] and row["evidence_complete"]
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return False
