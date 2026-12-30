#!/usr/bin/env python3
"""Read-only, per-task dual rankings from single-attempt Harbor GameRecords jobs."""
import argparse
import hashlib
import tomllib
import json
from pathlib import Path
import sys

from game_reports import summarize_trial
from game_runtime import validate_report_code
from game_conditions import report_record
from game_instances import validate_instance
from grade import grade

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/hsplines"))
from metric_rules import validate_metrics


def read(path):
    return json.loads(path.read_text())


def comparison_profile(plan, provenance, version, task_dir):
    # Keep potentially sensitive environment/agent settings out of exported JSON.
    agent = plan["agent"]
    limits = {key: value for key, value in agent.items() if "timeout" in key or "budget" in key}
    options = {key: value for key, value in agent.get("kwargs", {}).items()
               if any(term in key.lower() for term in ("budget", "timeout", "max_turn", "max_token", "max_cost"))}
    settings = {key: value for key, value in plan.items() if key not in {"agent", "task"}}
    settings.update(agent_limits=limits, options=options)
    data = json.dumps(settings, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    config = tomllib.loads((task_dir / "task.toml").read_text())
    # Staged task.toml includes the Agent identity. Keep every other setting,
    # the effective instruction and every packaged file bound across entrants.
    from harbor.publisher.packager import Packager
    selection = config["metadata"].get("instruction_selection", {})
    selection.pop("agent_id", None)
    files = {f.relative_to(task_dir).as_posix(): Packager.compute_file_hash(f)
             for f in Packager.collect_files(task_dir) if f != task_dir / "task.toml"}
    comparable = json.dumps([config, files], sort_keys=True, allow_nan=False).encode()
    return {"comparison_sha256": hashlib.sha256(comparable).hexdigest(), "harbor": version,
            "task_timeout_sec": config["agent"]["timeout_sec"],
            "timeout_multiplier": plan.get("timeout_multiplier", 1),
            "resource_enforcement": provenance["runtime"]["resource_enforcement_requested"],
            "settings_sha256": hashlib.sha256(data).hexdigest()}


def rankings(rows):
    """Filter once before assigning competition ranks on either official board."""
    qualified, incomplete, unfinished, invalid = [], [], [], []
    for row in rows:
        if "completed" not in row:
            invalid.append(row)
        elif row.get("evidence_complete") is not True or row.get("evidence_gaps") != []:
            incomplete.append(row)
        elif row["completed"]:
            qualified.append(row)
        else:
            unfinished.append(row)
    result = {"expected": len(rows), "completed": len(qualified),
              "empty_baseline": {"population": 0, "city_score": 500},
              "audit_incomplete": incomplete, "unfinished": unfinished, "invalid": invalid}
    for label, key in (("by_population", "population"), ("by_score", "city_score")):
        board = result[label] = []
        for index, row in enumerate(sorted(qualified, key=lambda r: -r[key]), start=1):
            rank = board[-1]["rank"] if board and board[-1][key] == row[key] else index
            board.append({"rank": rank, **row})
    return result


def matches_grade(rewards, verdict):
    """Check every numeric field exported by grade, ignoring monitor-only fields."""
    if not isinstance(rewards, dict):
        return False
    for key, expected in verdict.items():
        if not isinstance(expected, (int, float)):
            continue
        actual = rewards.get(key)
        # Harbor converts the verifier's boolean result_valid to a number.
        if type(actual) not in (int, float, type(expected)) or actual != expected:
            return False
    return True


def monitor_complete(root):
    """A verifier summary can outlive the collected samples it describes."""
    from task_conventions import rcb_monitor_inject

    monitor = rcb_monitor_inject.rcb_limits
    summary, samples, events = monitor.load_record(root / "artifacts/var/rcb-monitor")
    record = read(root / "verifier/resource_limits.json")
    count = record["monitor"]["n_samples"]
    return (isinstance(summary, dict) and summary.get("sealed") is True
            and type(count) is int and count == summary.get("n_samples") == len(samples)
            and summary.get("limits") == record["limits"] and summary.get("enforce") == record["enforced"]
            and not monitor.record_problems(summary, samples, events, record["limits"]))


def trial_row(path, plan, instance, **context):
    if path is None:
        return {"error": "missing_trial"}
    try:
        if "planned" not in context and read(path.parent / "lock.json") != plan:
            return {"error": "trial_lock_mismatch"}
        trial = summarize_trial(path, record=report_record(instance, "standard", plan["task"].get("digest")),
                                **context)
        if trial["error_category"] == "evidence":
            return {"error": "inconsistent_evidence"}
        if not trial["valid"] or trial["task"] != plan["task"]["name"]:
            return {"error": trial["invalid_reason"] or "invalid_trial"}
        final = read(path.parent / "artifacts/data/final.json")
        verdict = grade(final, instance, validate_metrics)
        metrics = verdict["native_metrics"]
        reward = read(path.parent / "verifier/reward.json")
        recorded = read(path)["verifier_result"]["rewards"]
        if (not verdict["result_valid"] or read(path.parent / "verifier/metrics.json") != verdict
                or not matches_grade(reward, verdict) or not matches_grade(recorded, verdict)
                or trial["native_metrics"] != metrics or trial["success"] != verdict["success"]):
            return {"error": "inconsistent_evidence"}
        completed = metrics["horizon_completed"] and trial["status"] == "success"
        gaps = list(trial["evidence_gaps"])
        if trial["evidence_complete"] and not monitor_complete(path.parent):
            gaps.append("monitor_artifacts_missing_or_inconsistent")
        return {"trial": trial["trial"], "completed": completed,
                "evidence_complete": trial["evidence_complete"] and not gaps, "evidence_gaps": gaps,
                "empty": metrics["population"] == 0,
                "reason": "bankruptcy" if metrics["bankrupt"] else final["reason"],
                **{key: metrics[key] for key in ("population", "city_score", "funds", "months")}}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"error": "missing_or_invalid_evidence"}


def report(jobs):
    from game_evidence import (PROVENANCE_SCHEMA, agent_identity, delivery_record, finished_job,
                               network_record, read_job)
    from game_runtime import report_scope
    from task_conventions import task_toml

    profiles, rows, seen = {}, {}, set()
    for job in jobs:
        provenance = read(job / "game-provenance.json")
        config, lock, attempts = read_job(job)
        job_id = str(finished_job(job, len(lock.trials)).id)
        if job_id in seen:
            raise ValueError("duplicate job")
        seen.add(job_id)
        agent = agent_identity(config.agents[0])
        scope = report_scope((read(p.task.path / "tests/instance.json")["benchmark"] for p in lock.trials), agent)
        if provenance.get("schema") != PROVENANCE_SCHEMA or provenance.get("report_scope") != scope:
            raise ValueError("missing or mismatched GameRecords provenance")
        validate_report_code(provenance)
        runtime = provenance["runtime"]
        actual = {p.task.name: job / trial / "result.json" for trial, p in attempts.items()}
        for binding in lock.trials:
            task = binding.task
            name = task.name
            if not name.startswith("hsplines-"):
                continue
            instance = read(task.path / "tests/instance.json")
            validate_instance(instance)
            if instance["benchmark"] != "hsplines":
                raise ValueError("unexpected benchmark")
            settings = task_toml(task.path)
            if delivery_record(task.path, settings, config) != provenance["instructions"][name]:
                raise ValueError("instruction delivery differs from frozen task")
            plan = binding.model_dump(mode="json")
            profile = comparison_profile(plan, provenance, lock.harbor.version, task.path)
            if profiles.setdefault(name, profile) != profile:
                raise ValueError(f"incomparable settings or task digest for {name}")
            path = actual.get(name)
            row = trial_row(path, plan, instance, planned=binding, job_id=job_id, require_output=True,
                            enforce=bool(profile["resource_enforcement"]))
            if "completed" in row:
                restricted = settings["agent"]["network_mode"] != "public"
                policy = (runtime.get("network_policies") or {}).get(path.parent.name)
                network = network_record(binding, policy, inference_host=runtime.get("harbor_inference_host"),
                                         require_isolation=restricted)
                if (not network or runtime.get("game_network") != ("restricted" if restricted else "public")
                        or runtime.get("agent_extra_allowed_hosts") != list(binding.agent.extra_allowed_hosts)):
                    row = {"error": "invalid_network_evidence"}
                elif network["unknown_model_hosts"]:
                    row["evidence_gaps"].append("network_grant_source_unknown")
                    row["evidence_complete"] = False
            rows.setdefault(name, []).append({"job": str(job), "agent": agent, "model": binding.agent.model_name,
                                               "digest": task.digest, **row})
    if not rows:
        raise ValueError("no hsplines tasks in job locks")
    return {key: {"profile": profiles[key], **rankings(group)} for key, group in sorted(rows.items())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(report([job.resolve() for job in args.jobs]), indent=2, allow_nan=False))
