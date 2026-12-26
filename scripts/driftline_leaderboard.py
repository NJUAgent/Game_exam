#!/usr/bin/env python3
"""Rank complete, comparable Driftline jobs. Never run a submitted program."""

import argparse
import csv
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
    frozen = lock.task
    data = trial / "artifacts/data"
    rewards = read(trial / "verifier/reward.json")
    check_monitor(trial, rewards)
    row = summarize_trial(path, planned=lock, enforce=True, job_id=job_id)
    if (
        not row["valid"]
        or frozen.name != task.name
        or frozen.digest != digest(Path(frozen.path))
        or read(Path(frozen.path) / "tests/instance.json") != instance
        or lock.timeout_multiplier != 1
        or lock.agent_timeout_multiplier not in (None, 1)
        or row["exception"] not in (None, "AgentTimeoutError")
        or read(data / "end.json")["trial"] != trial.name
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
    from game_evidence import PROVENANCE_SCHEMA, agent_identity, finished_job, read_job
    from game_reports import write_harbor_report
    from game_run_status import report_complete
    from task_conventions import digest

    provenance = read(job / "game-provenance.json")
    runtime = provenance["runtime"]
    config, lock, attempts = read_job(job)
    result = finished_job(job, len(TASKS))
    if (
        provenance.get("schema") != PROVENANCE_SCHEMA
        or provenance["status"] != "complete"
        or runtime.get("game_network") != "restricted"
        or runtime.get("resource_enforcement_requested") != 1
        or len(lock.trials) != len(TASKS)
        or len(attempts) != len(TASKS)
        or {entry.task.name for entry in attempts.values()} != set(TASKS)
    ):
        raise ValueError(f"{job.name}: expected a complete restricted two-course job")
    # Rebuild from Harbor locks and evidence. Do not trust a saved report or convenience score.
    if not report_complete(write_harbor_report(job)):
        raise ValueError(f"{job.name}: incomplete Harbor evidence")
    participant = config.agents[0]
    tracks = {}
    for trial, entry in attempts.items():
        name = entry.task.name
        source = provenance["instructions"][name]
        if source.get("exam_digest") != digest(plans[name].path):
            raise ValueError(f"{name}: source task differs from the current suite")
        tracks[TASKS[name]] = audit_trial(
            job / trial / "result.json", entry, plans[name], str(result.id)
        )
    return dict(
        agent=agent_identity(participant),
        model=participant.model_name,
        job=job.name,
        **totals(tracks),
    )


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
    sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/driftline"))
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
