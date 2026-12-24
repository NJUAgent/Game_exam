#!/usr/bin/env python3
"""Rank complete, comparable Driftline jobs. Never run a submitted program."""

import argparse
import csv
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKS = ("crossover", "showcase")
TASKS = {f"driftline-{track}-i01-standard": track for track in TRACKS}
CONTROLS = {"oracle", "nop"}


def read(path):
    return json.loads(path.read_text())


def totals(tracks):
    """One verified high-water mark and one charged time per fixed course."""
    if set(tracks) != set(TRACKS):
        raise ValueError("both Driftline tracks are required")
    progress = sum(Fraction(m["best_mm"], m["length_mm"]) for m in tracks.values()) / 2
    return {
        "overall_completion": float(progress),
        "completion_fraction": str(progress),
        "total_time_ms": sum(m["rank_time_ms"] for m in tracks.values()),
        "tracks": {
            name: {
                k: m[k]
                for k in (
                    "progress",
                    "best_mm",
                    "length_mm",
                    "rank_time_ms",
                    "end_reason",
                )
            }
            for name, m in tracks.items()
        },
    }


def check_monitor(trial, rewards):
    evidence = trial / "artifacts/var/rcb-monitor/summary.json"
    try:
        summary = read(evidence)
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"{trial.name}: missing or unreadable resource monitor summary"
        ) from exc
    if (
        not isinstance(summary, dict)
        or summary.get("sealed") is not True
        or summary.get("scope_seen") is not True
        or type(summary.get("n_samples")) is not int
        or summary["n_samples"] < 1
        or rewards.get("resource_monitor_missing") != 0
    ):
        raise ValueError(
            f"{trial.name}: incomplete resource monitoring (check scope_seen, n_samples and resource_monitor_missing)"
        )
    if rewards.get("resource_limit_exceeded") != 0:
        raise ValueError(f"{trial.name}: missing or failed resource limit check")


def write_totals(job):
    """Convenience summary only. A partial selection has no two-course result."""
    from game_reports import summarize_trial

    tracks = {}
    for path in sorted(job.glob("*/result.json")):
        row = summarize_trial(path)
        family = TASKS.get(row["task"])
        if not family:
            continue
        if not row["valid"] or family in tracks:
            return
        check_monitor(path.parent, read(path.parent / "verifier/reward.json"))
        tracks[family] = row["native_metrics"]
    if set(tracks) == set(TRACKS):
        (job / "driftline-score.json").write_text(
            json.dumps(totals(tracks), indent=2, allow_nan=False) + "\n"
        )


def identity(agent):
    return agent["name"], agent.get("model_name")


def audit_trial(path, lock, plan, job_id):
    from game_reports import summarize_trial
    from grade import grade
    from task_conventions import digest

    from game_first_exam.benchmarks.driftline.metric_rules import (
        validate_metrics,
        verify,
    )

    task, _, instance = plan
    trial = path.parent
    result = read(path)
    cfg = result["config"]
    agent = cfg["agent"]
    frozen = lock["task"]
    data = trial / "artifacts/data"
    rewards = read(trial / "verifier/reward.json")
    check_monitor(trial, rewards)
    row = summarize_trial(path)
    if (
        not row["valid"]
        or read(trial / "lock.json") != lock
        or frozen["type"] != "local"
        or frozen["digest"] != digest(task)
        or frozen["digest"] != digest(Path(frozen["path"]))
        or cfg["task"]["path"] != frozen["path"]
        or cfg["job_id"] != job_id
        or cfg["trial_name"] != trial.name
        or cfg.get("source_trial")
        or lock.get("timeout_multiplier", 1) != 1
        or lock.get("agent_timeout_multiplier") not in (None, 1)
        or row["exception"] not in (None, "AgentTimeoutError")
        or row["task"] != task.name
        or result["trial_name"] != trial.name
        or read(data / "end.json")["trial"] != trial.name
        or identity(agent) != identity(lock["agent"])
        or cfg["timeout_multiplier"] != 1
        or cfg.get("agent_timeout_multiplier") not in (None, 1)
        or agent.get("override_timeout_sec") is not None
        or agent.get("max_timeout_sec") is not None
        or agent.get("resume_trajectory")
        or agent.get("load_trajectory")
    ):
        raise ValueError(f"{trial.name}: invalid trial, task, agent or budget")

    final = read(data / "final.json")
    submitted = final["submission_sha256"] is not None
    if (
        not (data / "start.json").is_file()
        or submitted != (data / "accepted.json").exists()
        or submitted != (data / "sealed.json").exists()
        or (submitted and read(data / "accepted.json") != read(data / "sealed.json"))
    ):
        raise ValueError(f"{trial.name}: missing clock or inconsistent submission")
    expected = grade(final, instance, validate_metrics)
    verify(data, final, instance)
    if (
        not expected["result_valid"]
        or read(trial / "verifier/metrics.json") != expected
        or rewards != result["verifier_result"]["rewards"]
        or any(
            rewards.get(k) != v
            for k, v in expected.items()
            if isinstance(v, (int, float))
        )
    ):
        raise ValueError(f"{trial.name}: inconsistent verifier evidence")
    return expected["native_metrics"]


def audit(job, plans):
    from game_runtime import validate_report_code

    provenance = read(job / "game-provenance.json")
    validate_report_code(provenance)
    images = provenance["runtime_images"]
    lock = read(job / "lock.json")
    result = read(job / "result.json")
    config = read(job / "config.json")
    trials = lock["trials"]
    by_task = {t["task"]["name"]: t for t in trials}
    paths = sorted(job.glob("*/result.json"))
    if (
        provenance["status"] != "complete"
        or not images["complete"]
        or hashlib.sha256((job / "runtime-images.json").read_bytes()).hexdigest()
        != images["sha256"]
        or config.get("n_attempts", 1) != 1
        or lock["retry"]["max_retries"] != 0
        or not result["finished_at"]
        or result["n_total_trials"] != 2
        or len(trials) != 2
        or len(paths) != 2
        or set(by_task) != set(TASKS)
        or trials[0]["agent"] != trials[1]["agent"]
    ):
        raise ValueError(
            f"{job.name}: expected one complete, single-agent two-course job"
        )
    agent, model = identity(trials[0]["agent"])
    if not agent:
        raise ValueError(f"{job.name}: missing agent identity")
    tracks = {}
    for path in paths:
        name = read(path.parent / "lock.json")["task"]["name"]
        if name not in TASKS or TASKS[name] in tracks:
            raise ValueError(f"{job.name}: unknown or repeated course")
        tracks[TASKS[name]] = audit_trial(
            path, by_task[name], plans[name], result["id"]
        )
    return dict(agent=agent, model=model, job=job.name, **totals(tracks))


def leaderboard(rows):
    def key(row):
        return -Fraction(row["completion_fraction"]), row["total_time_ms"]

    ranked, checks = [], []
    seen = set()
    previous = None
    for row in sorted(rows, key=key):
        participant = (row["agent"], row["model"])
        if participant in seen:
            raise ValueError(f"duplicate agent and model: {participant}")
        seen.add(participant)
        if row["agent"] in CONTROLS:
            checks.append(row)
            continue
        if key(row) != previous:
            rank = len(ranked) + 1
            previous = key(row)
        ranked.append(dict(rank=rank, **row))
    return {"ranking": ranked, "controls": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "jobs",
        type=Path,
        nargs="+",
        help="one complete GameRecords job per agent/model",
    )
    parser.add_argument("--csv", type=Path, help="also write ranked agents as CSV")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    from prepare_games import load_suite

    suite, plans = load_suite(ROOT / "configs/game_suites/driftline.toml")
    try:
        board = leaderboard(audit(job.resolve(), plans) for job in args.jobs)
    except (
        KeyError,
        OSError,
        TypeError,
        ValueError,
        EOFError,
        IndexError,
        AttributeError,
    ) as exc:
        parser.error(f"invalid Driftline evidence: {exc}")
    if args.csv:
        fields = [
            "rank",
            "agent",
            "model",
            "overall_completion",
            "completion_fraction",
            "total_time_ms",
            "job",
        ]
        with args.csv.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(board["ranking"])
    print(
        json.dumps(
            {"suite": suite["name"], "version": suite["version"], **board},
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
