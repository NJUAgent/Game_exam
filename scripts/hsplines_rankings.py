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
from game_schemas import register_schemas
from grade import grade
from config_schema import validate_instance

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
    return {"digest": plan["task"]["digest"], "harbor": version,
            "task_timeout_sec": config["agent"]["timeout_sec"],
            "timeout_multiplier": plan.get("timeout_multiplier", 1),
            "resource_enforcement": provenance["runtime"]["resource_enforcement_requested"],
            "settings_sha256": hashlib.sha256(data).hexdigest()}


def rankings(rows):
    """Competition ranking. Only completed cities qualify, including empty cities."""
    complete = [row for row in rows if row.get("completed")]
    result = {"expected": len(rows), "completed": len(complete),
              "empty_baseline": {"population": 0, "city_score": 500},
              "unfinished": [r for r in rows if r.get("completed") is False],
              "invalid": [r for r in rows if "completed" not in r]}
    for label, key in (("by_population", "population"), ("by_score", "city_score")):
        board = result[label] = []
        for index, row in enumerate(sorted(complete, key=lambda r: -r[key]), start=1):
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


def trial_row(path, plan, instance):
    if path is None:
        return {"error": "missing_trial"}
    try:
        if read(path.parent / "lock.json") != plan:
            return {"error": "trial_lock_mismatch"}
        trial = summarize_trial(path)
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
        return {"trial": trial["trial"], "completed": completed,
                "empty": metrics["population"] == 0,
                "reason": "bankruptcy" if metrics["bankrupt"] else final["reason"],
                **{key: metrics[key] for key in ("population", "city_score", "funds", "months")}}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"error": "missing_or_invalid_evidence"}


def report(jobs):
    from harbor.publisher.packager import Packager
    register_schemas()
    profiles, rows = {}, {}
    if len(set(jobs)) != len(jobs):
        raise ValueError("duplicate job")
    for job in jobs:
        provenance = read(job / "game-provenance.json")
        validate_report_code(provenance)
        lock = read(job / "lock.json")
        actual = {}
        for result in job.glob("*/result.json"):
            task = read(result.parent / "lock.json")["task"]["name"]
            if task in actual:
                raise ValueError(f"multiple results for {task} in {job}")
            actual[task] = result
        planned = set()
        for plan in lock["trials"]:
            task, agent = plan["task"], plan["agent"]
            name = task["name"]
            if name in planned or task["type"] != "local":
                raise ValueError("expected unique local tasks")
            planned.add(name)
            if not name.startswith("hsplines-"):
                continue
            directory = Path(task["path"])
            if "sha256:" + Packager.compute_content_hash(directory)[0] != task["digest"]:
                raise ValueError(f"{name} changed since launch")
            instance = read(directory / "tests/instance.json")
            validate_instance(instance)
            if instance["benchmark"] != "hsplines" or directory.name != name:
                raise ValueError("unexpected benchmark")
            profile = comparison_profile(plan, provenance, lock["harbor"]["version"], directory)
            if profiles.setdefault(name, profile) != profile:
                raise ValueError(f"incomparable settings or task digest for {name}")
            row = trial_row(actual.get(name), plan, instance)
            rows.setdefault(name, []).append({"job": str(job), "agent": agent["name"],
                                               "model": agent.get("model_name"), **row})
        if actual.keys() - planned:
            raise ValueError("unexpected trial outside job lock")
    if not rows:
        raise ValueError("no hsplines tasks in job locks")
    return {key: {"profile": profiles[key], **rankings(group)} for key, group in sorted(rows.items())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(report([job.resolve() for job in args.jobs]), indent=2, allow_nan=False))
