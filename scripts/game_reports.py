#!/usr/bin/env python3
"""Derived game scores from Harbor evidence; never schedules or runs trials."""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "game_first_exam/runtime"))
from config_schema import validate_metric_spec
from game_runtime import (
    RUNNER_VERSION,
    validate_report_code,
)
from reducers import resolve
from write_task_results import classify, load_json


def summarize_trial(path):
    result = json.loads(path.read_text())
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    status, reason, _ = classify(path.parent, result, rewards)
    final = load_json(path.parent / "artifacts/data/final.json") or load_json(path.parent / "verifier/final.json")
    metrics = load_json(path.parent / "verifier/metrics.json")
    error_category = metrics.get("error_category") or final.get("error_category")
    if status == "not_a_result" and not error_category:
        error_category = "infrastructure"
    timing = {}
    elapsed = final.get("elapsed_seconds")
    if final.get("benchmark") == "openttd_bench":
        from game_first_exam.benchmarks.openttd_bench.score_exam import timings
        timing = timings(result, final)
        elapsed = timing["control_seconds"]
    return {
        "error_category": error_category,
        "outcome_class": error_category or ("success" if status == "success" else "game_failure"),
        "model_usage": {
            k: (result.get("agent_result") or {}).get(k)
            for k in ("n_input_tokens", "n_output_tokens", "n_cache_tokens", "cost_usd")
        },
        "task": result.get("task_name", "").rsplit("/", 1)[-1],
        "trial": path.parent.name,
        "valid": status != "not_a_result",
        "status": status,
        "invalid_reason": reason,
        "success": rewards.get("success"),
        "steps": rewards.get("steps"),
        "return": rewards.get("return"),
        "native_metrics": metrics.get("native_metrics", final.get("metrics")) or {},
        "invalid_actions": final.get("invalid_actions"),
        "terminal_reason": final.get("reason"),
        "elapsed_seconds": elapsed,
        **timing,
        "resource_monitor_missing": rewards.get("resource_monitor_missing"),
        "resource_enforced": rewards.get("resource_enforced"),
        "exception": (result.get("exception_info") or {}).get("exception_type"),
        "artifacts": str(path.parent / "artifacts"),
    }


def aggregate(trials, records):
    unexpected = {row["task"] for row in trials} - records.keys()
    if unexpected:
        raise ValueError(f"trials outside frozen suite: {sorted(unexpected)}")
    groups = {}
    for name, record in records.items():
        validate_metric_spec(record["metric_spec"])
        group = groups.setdefault(
            record["benchmark"],
            {
                "expected": 0,
                "valid": 0,
                "missing": 0,
                "infra_errors": 0,
                "environment_errors": 0,
                "infrastructure_errors": 0,
                "evidence_errors": 0,
                "metric_spec": record["metric_spec"],
                "successes": 0,
                "success_label": record["metric_spec"]["success_label"],
                "primary_metric": record["metric_spec"]["primary"],
                "families": {},
                "rows": [],
            },
        )
        if group["metric_spec"] != record["metric_spec"]:
            raise ValueError("incompatible metric definitions within benchmark")
        group["expected"] += 1
        family = group["families"].setdefault(record["family"], {"expected": 0, "rows": []})
        family["expected"] += 1
        matches = [row for row in trials if row["task"] == name]
        if not matches:
            group["missing"] += 1
            continue
        if len(matches) != 1:
            raise ValueError(f"multiple attempts for {name}; void infrastructure attempts explicitly first")
        row = matches[0]
        row.update({k: record[k] for k in ("benchmark", "family", "seed", "digest")})
        row["primary_metric"] = group["primary_metric"]
        row["primary_score"] = row["native_metrics"].get(group["primary_metric"])
        if not row["valid"]:
            group["infra_errors"] += 1
            category = row.get("error_category") or "infrastructure"
            group[
                {"environment": "environment_errors", "evidence": "evidence_errors"}.get(
                    category, "infrastructure_errors"
                )
            ] += 1
            continue
        if type(row["primary_score"]) not in (int, float) or not math.isfinite(row["primary_score"]):
            raise ValueError(f"missing or nonfinite primary score in valid trial: {name}")
        group["valid"] += 1
        group["successes"] += int(row["success"] == 1)
        group["rows"].append(row)
        family["rows"].append(row)
    for group in groups.values():
        rows = group.pop("rows")
        group["complete"] = group["valid"] == group["expected"]
        group["mean_primary_score"] = mean(row["primary_score"] for row in rows) if rows else None
        group["success_rate"] = group["successes"] / group["valid"] if rows else None
        group["mean_steps"] = mean(row["steps"] for row in rows) if rows else None
        observed = []
        for family in group["families"].values():
            selected = family.pop("rows")
            family["valid"] = len(selected)
            family["successes"] = sum(row["success"] == 1 for row in selected)
            family["mean_primary_score"] = mean(row["primary_score"] for row in selected) if selected else None
            if selected:
                observed.append(family["mean_primary_score"])
        group["macro_primary_score"] = mean(observed) if group["complete"] else None
        group["observed_macro_primary_score"] = mean(observed) if observed else None
        spec = group["metric_spec"]
        extra = resolve(spec["reducer"], spec["reducer_version"])(rows, group["complete"])
        if extra.keys() & group.keys():
            raise ValueError("reducer cannot overwrite common completeness/accounting fields")
        group.update(extra)
    valid = sum(group["valid"] for group in groups.values())
    return {
        "benchmarks": groups,
        "expected_trials": len(records),
        "valid_trials": valid,
        "complete": valid == len(records),
    }


def write_report(job, snapshot, output=None, configuration_link="suite-snapshot.json"):
    validate_report_code(snapshot)
    output_dir = Path(output) if output is not None else job
    output_dir.mkdir(parents=True, exist_ok=True)
    trials = [summarize_trial(path) for path in sorted(job.glob("*/result.json"))]
    summary = {
        **snapshot,
        "report_runner_version": RUNNER_VERSION,
        "trials": trials,
        **aggregate(trials, snapshot["tasks"]),
    }
    railway = summary["benchmarks"].get("openttd_bench")
    if railway is not None:
        # A filtered job can be complete for this invocation but incomplete for the exam.
        railway["exam_score_100"] = None
        if len(summary["benchmarks"]) == 1 and snapshot.get("model"):
            from game_first_exam.benchmarks.openttd_bench.score_exam import score
            exam = score([job])
            railway["exam"] = exam
            railway["exam_score_100"] = exam["score_100"]
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    fields = [
        "task",
        "benchmark",
        "family",
        "seed",
        "valid",
        "status",
        "invalid_reason",
        "success",
        "primary_metric",
        "primary_score",
        "return",
        "steps",
        "terminal_reason",
        "elapsed_seconds",
        "resource_monitor_missing",
        "resource_enforced",
        "invalid_actions",
        "error_category",
        "outcome_class",
        "digest",
        "trial",
    ]
    if railway is not None:
        fields.extend(["agent_setup_seconds", "control_seconds", "settlement_seconds", "verifier_seconds"])
    with (output_dir / "episodes.csv").open("w", newline="") as output:
        writer = csv.DictWriter(output, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(trials)
    fmt = lambda value: "—" if value is None else f"{value:.4f}"
    lines = [
        "# Game evaluation",
        "",
        f"Suite: {snapshot['suite']}; agent: {snapshot['agent']}; model: {snapshot['model']}.",
        "",
        f"Valid episodes: {summary['valid_trials']}/{summary['expected_trials']}; complete: {summary['complete']}.",
        "",
        "| Benchmark | Valid / planned | Primary metric | Observed mean | Complete family macro | Success definition | Successes |",
        "| --- | ---: | --- | ---: | ---: | --- | ---: |",
    ]
    notes = []
    for benchmark, group in summary["benchmarks"].items():
        lines.append(
            f"| {benchmark} | {group['valid']}/{group['expected']} | {group['primary_metric']} | "
            f"{fmt(group['mean_primary_score'])} | {fmt(group['macro_primary_score'])} | "
            f"{group['success_label']} | {group['successes']}/{group['valid']} |"
        )
        if "crafter_score" in group:
            notes += [
                "",
                f"Crafter achievement score: {fmt(group['crafter_score'])} (0–100); individual achievement rates in summary.json.",
                "",
            ]
    if railway is not None:
        value = railway["exam_score_100"]
        notes.extend([
            "",
            "OpenTTD exam score (0–100) " + (f"**{value:.1f}**" if value is not None else "**unavailable**"),
            "The observed mean and family macro above are diagnostics. Only a complete weighted exam has a total.",
            "Use `game_first_exam/benchmarks/openttd_bench/score_exam.py` for multiple jobs in run order.",
            "OpenTTD elapsed_seconds measures company control. Setup and settlement appear separately in the CSV.",
        ])
    lines += notes
    lines += [
        "",
        "No cross-benchmark score is computed. A Crafter milestone failure is still a valid achievement score.",
        "One fresh session per frozen instance; no automatic retries. Valid failures remain counted.",
        "Environment faults, infrastructure failures and invalid evidence are separate invalid outcomes, not model failures.",
        "Live grading trusts the isolated simulator and collection boundary. Privileged grading independently replays the submitted actions in the verifier.",
        "Partial observed means are labelled; complete macro scores require every planned episode to be valid.",
        "This is a fixed-model public-network integration track, not the original RL training protocol or an official leaderboard reproduction.",
        "",
        f"[Episode CSV](episodes.csv) · [Full summary and evidence paths](summary.json) · [Harbor run lock]({configuration_link})",
    ]
    (output_dir / "REPORT.md").write_text("\n".join(lines) + "\n")
    return summary


def write_harbor_report(job):
    """Read task identity and run settings from Harbor's lock, not a second run snapshot."""
    from harbor.publisher.packager import Packager
    from config_schema import validate_instance
    from game_schemas import register_schemas

    job = Path(job).resolve()
    provenance = json.loads((job / "game-provenance.json").read_text())
    validate_report_code(provenance)
    lock = json.loads((job / "lock.json").read_text())
    config = json.loads((job / "config.json").read_text())
    register_schemas()
    records = {}
    agents = set()
    for trial in lock["trials"]:
        task = trial["task"]
        if task["type"] != "local" or not task.get("path"):
            raise ValueError("game summary requires retained local task copies")
        name = task["name"]
        if name in records:
            raise ValueError("game summary requires one attempt and one agent per task")
        path = Path(task["path"])
        actual, _ = Packager.compute_content_hash(path)
        if "sha256:" + actual != task["digest"]:
            raise ValueError(f"{name}: task contents differ from Harbor lock")
        instance = json.loads((path / "tests/instance.json").read_text())
        validate_instance(instance)
        records[name] = {k: instance[k] for k in ("benchmark", "family", "seed", "metric_spec")}
        records[name]["digest"] = task["digest"]
        agents.add((trial["agent"].get("name"), trial["agent"].get("model_name")))
    if not records or len(agents) != 1:
        raise ValueError("game summary requires a nonempty single-agent job")
    # Result locks must belong to the same planned task contents; rejected attempts
    # cannot silently replace a task or improve the denominator.
    for result in job.glob("*/result.json"):
        trial_lock = json.loads((result.parent / "lock.json").read_text())
        task = trial_lock["task"]
        if task["name"] not in records or task["digest"] != records[task["name"]]["digest"]:
            raise ValueError("trial task differs from Harbor job lock")
    agent, model = next(iter(agents))
    context = {
        "suite": config["job_name"],
        "agent": agent,
        "model": model,
        "tasks": records,
        "report_code_sha256": provenance["report_code_sha256"],
        "configuration_source": "../config.json",
        "lock_source": "../lock.json",
    }
    return write_report(job, context, output=job / "game-report", configuration_link="../lock.json")


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    args = parser.parse_args()
    summary = write_harbor_report(args.job)
    print(json.dumps(summary["benchmarks"], indent=2))
    return 0 if summary["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
