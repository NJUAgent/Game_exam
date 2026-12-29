#!/usr/bin/env python3
"""Rank individual hour-long KAtomic trials from local Harbor job directories."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_games import load_suite
from game_schemas import load_schema
from game_evidence import delivery_record, finished_job, network_record, read_job
from game_reports import summarize_trial
from task_conventions import task_toml

schema = load_schema("katomic-campaign")


def unix_ns(iso_time):
    delta = datetime.fromisoformat(iso_time) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return ((delta.days * 86400 + delta.seconds) * 10**6 + delta.microseconds) * 1000


def read_trial(path, task_digest, instance_digest):
    trial = json.loads(path.read_text())
    directory = path.parent
    job = directory.parent
    settings, _, attempts = read_job(job)
    completed = finished_job(job, len(attempts))
    plan = attempts[directory.name]
    task = plan.task
    staged = task_toml(task.path)
    delivery = delivery_record(task.path, staged, settings)
    provenance = json.loads((job / "game-provenance.json").read_text())
    runtime = provenance["runtime"]
    if (provenance["status"] != "complete" or runtime["game_network"] != "restricted"
            or delivery != provenance["instructions"][task.name]
            or delivery["exam_digest"] != task_digest or staged["agent"]["timeout_sec"] != schema.SECONDS
            or not network_record(plan, runtime["network_policies"][directory.name],
                                  inference_host=runtime.get("harbor_inference_host"), require_isolation=True)):
        raise ValueError("incompatible campaign source, delivery or network evidence")
    config = trial["config"]
    agent = config["agent"]
    if (config["timeout_multiplier"] != 1
            or config["agent_timeout_multiplier"] not in (None, 1)
            or agent["override_timeout_sec"] is not None or agent["max_timeout_sec"] is not None):
        raise ValueError("incompatible task digest or time budget")
    rewards = (trial.get("verifier_result") or {}).get("rewards") or {}
    record = {"metric_spec": {"primary": "campaign_score", "success_label": "all_levels_solved"},
              "instance_sha256": instance_digest}
    summary = summarize_trial(path, planned=plan, job_id=str(completed.id), record=record, require_output=True)
    if not summary["valid"]:
        raise ValueError(summary["invalid_reason"])

    final = json.loads((directory / "artifacts/data/final.json").read_text())
    verdict = json.loads((directory / "verifier/metrics.json").read_text())
    metrics = verdict["native_metrics"]
    clears = metrics["first_clears"]
    if (final["instance_sha256"] != instance_digest or not verdict["result_valid"] or not final["result_valid"]
            or rewards["result_valid"] != 1 or rewards["graded_by_live"] != 1
            or verdict["primary_metric"] != "campaign_score" or final["metrics"] != metrics
            or final["steps"] != verdict["steps"] or rewards["steps"] != verdict["steps"]
            or rewards["primary_score"] != verdict["primary_score"]
            or metrics["campaign_score"] != verdict["primary_score"]
            or verdict["primary_score"] != round(100 * len(clears) / schema.COUNT, 6)
            or any(type(c["level"]) is not int or not 1 <= c["level"] <= schema.COUNT for c in clears)
            or metrics["completed_count"] != len(clears) or len({c["level"] for c in clears}) != len(clears)):
        raise ValueError("inconsistent simulator and verifier evidence")

    # Include code authoring before the first request, not just simulator elapsed time.
    execution = trial["agent_execution"]
    start = unix_ns(execution["started_at"])
    end = min(unix_ns(execution["finished_at"]), start + schema.SECONDS * 10**9)
    times = [c["unix_ns"] for c in clears]
    commands = metrics["command_times_ns"]
    if (end < start or len(commands) != final["steps"]
            or any(type(t) is not int or t < start for t in commands)
            or any(a >= b for a, b in zip(commands, commands[1:]))
            or any(not 1 <= c["step"] <= len(commands) or c["unix_ns"] != commands[c["step"]-1]
                   for c in clears)
            or any(type(t) is not int or t < start for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("inconsistent first-clear clock")
    # A delayed process shutdown must never extend the leaderboard window.
    timely = [(t - start) / 10**9 for t in times if t < end]
    info = trial["agent_info"]
    return {"trial": trial["trial_name"], "agent": info["name"],
            "model": (info.get("model_info") or {}).get("name") or agent["model_name"] or "—",
            "cleared": len(timely), "score": round(100 * len(timely) / schema.COUNT, 6),
            "last_clear_s": timely[-1] if timely else None, "commands": sum(t < end for t in commands),
            "native_moves": metrics["native_moves"],
            "clears": [{"level": c["level"], "elapsed_s": t} for c, t in zip(clears, timely)]}


def rank(rows):
    def key(row):
        return -row["cleared"], row["last_clear_s"], row["commands"]

    rows.sort(key=key)
    for index, row in enumerate(rows):
        tied = index and key(row) == key(rows[index - 1])
        row["rank"] = rows[index - 1]["rank"] if tied else index + 1
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    parser.add_argument("--json", action="store_true", help="include each level's first-clear time")
    args = parser.parse_args()
    _, plans = load_suite("katomic")
    (task, _, instance), = plans.values()
    task_digest = (task / "DIGEST").read_text().strip()
    rows = {}
    for job in args.jobs:
        for path in sorted(job.glob("*/result.json")):
            try:
                row = read_trial(path, task_digest, schema.digest(instance))
            except (ValueError, KeyError, TypeError, OSError) as exc:
                print(f"Excluded {path.parent}: {exc}", file=sys.stderr)
                continue
            rows[row["trial"]] = row
    if not rows:
        parser.error("no comparable, graded KAtomic campaign trials")
    ranked = rank(list(rows.values()))
    if args.json:
        print(json.dumps(ranked, indent=2, ensure_ascii=False))
        return
    print("| Rank | Agent | Model | Cleared | Score | Last clear (s) | Commands | Trial |")
    print("|---:|---|---|---:|---:|---:|---:|---|")
    for row in ranked:
        last = "—" if row["last_clear_s"] is None else f'{row["last_clear_s"]:.9f}'
        print(f"| {row['rank']} | {row['agent']} | {row['model']} | {row['cleared']}/{schema.COUNT} | "
              f"{row['score']:.2f} | {last} | {row['commands']} | {row['trial']} |")


if __name__ == "__main__":
    main()
