"""Rank trusted Harbor GameRecords jobs for LSY Drone Racing on one frozen test panel."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "game_first_exam/benchmarks/lsy_drone_racing"))
from metric_rules import rank_key, score
from game_reports import grading_issue

TASK = "lsy-drone-racing-level2-i01-standard"


def check_trace(verifier, rows):
    """Reconcile the trusted step log with every row, including early controller exits."""
    recording = json.loads((verifier / "recording.json").read_bytes())
    trace = verifier / "episode.jsonl"
    with trace.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != recording["episode_sha256"]:
            raise ValueError("episode digest mismatch")
    with trace.open() as stream:
        for row in rows:
            gates = total = 0
            terminal = truncated = False
            for i in range(row["steps"] + 1):
                e = json.loads(stream.readline())
                if (e["race"], e["step"]) != (row["race"], i) or terminal or truncated:
                    raise ValueError("unexpected race, step or action after end")
                if row["status"] == "no_entry":
                    if e.get("status") != "no_entry" or "action" in e:
                        raise ValueError("unexpected action without a submission")
                    continue
                count = e["obs"]["n_gates_passed"]
                if not i:
                    if count or "action" in e:
                        raise ValueError("invalid reset")
                    continue
                if (len(e["action"]) != 16 or not all(type(x) in (int, float) and math.isfinite(x)
                                                       for x in e["action"])
                        or count not in (gates, gates + 1) or e["reward"] != -int(count == 5)):
                    raise ValueError("invalid action, gate progress or reward")
                gates, total = count, total + e["reward"]
                terminal, truncated = e["terminated"], e["truncated"]
            if row["status"] != "no_entry" and (
                    (gates, total, terminal, truncated) != (row["gates"], row["native_return"],
                                                            row["terminated"], row["truncated"])):
                raise ValueError("trajectory differs from terminal evidence")
        if stream.readline():
            raise ValueError("unexpected trailing action")


def read_job(job):
    summary = json.loads((job / "game-report/summary.json").read_text())
    trials = [t for t in summary["trials"] if t["task"] == TASK]
    if len(trials) != 1 or trials[0]["valid"] is not True:
        raise ValueError(f"{job}: expected one valid LSY trial")
    trial = trials[0]
    verifier = job / trial["trial"] / "verifier"
    event = json.loads((verifier / "event.json").read_text())
    reward = json.loads((verifier / "reward.json").read_text())
    metrics = score(event["results"])
    task = summary["tasks"][TASK]
    native = json.loads((verifier.parent / "result.json").read_bytes())
    report = json.loads((verifier / "metrics.json").read_bytes())
    final = json.loads((verifier / "final.json").read_bytes())
    practice = json.loads((verifier.parent / "artifacts/data/practice.json").read_bytes())
    if (grading_issue(native["verifier_result"]["rewards"], report, final, "completion_rate", reward)
            or report["native_metrics"] != metrics or practice != event["practice"]
            or final["instance_sha256"] != task["instance_sha256"]
            or task["digest"] != trial["digest"]
            or reward["steps"] != sum(r["steps"] for r in event["results"])
            or reward["return"] != sum(r.get("native_return", 0) for r in event["results"])):
        raise ValueError(f"{job}: Harbor and verifier evidence disagree")
    check_trace(verifier, event["results"])
    if (metrics != trial["native_metrics"] or reward["infra_error"] != 0
            or reward["success"] != metrics["qualified"] or trial["success"] != metrics["qualified"]
            or reward["primary_score"] != metrics["completion_rate"]
            or any(event[k] != v for k, v in metrics.items())):
        raise ValueError(f"{job}: inconsistent score or invalid reward")
    if trial["primary_score"] != metrics["completion_rate"]:
        raise ValueError(f"{job}: inconsistent trial score")
    files = event["files"]
    if files is None:
        if any(r["status"] != "no_entry" for r in event["results"]):
            raise ValueError(f"{job}: missing submission evidence")
    else:
        directory = verifier.parent / "artifacts/app/output/submission"
        if ("controller.py" not in files or any(r["status"] == "no_entry" for r in event["results"])
                or directory.is_symlink()):
            raise ValueError(f"{job}: inconsistent submission")
        actual = {}
        for path in directory.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError(f"{job}: invalid archived file")
            if path.is_file():
                with path.open("rb") as stream:
                    actual[path.relative_to(directory).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
        if files != actual:
            raise ValueError(f"{job}: archived submission mismatch")
    if hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest() != event["source_sha256"]:
        raise ValueError(f"{job}: inconsistent submission digest")
    # Staged package digests include the Agent ID. Compare the underlying Exam
    # and delivered prompt so two different entrants can share one competition.
    instruction = task["instruction"]
    if trial["instruction_sha256"] != instruction["effective_sha256"]:
        raise ValueError(f"{job}: inconsistent instruction evidence")
    identity = (instruction["exam_digest"], event["practice"]["instance_sha256"],
                event["panel_sha256"], instruction["effective_sha256"])
    if not re.fullmatch("sha256:[0-9a-f]{64}", identity[0]) or not all(
            re.fullmatch("[0-9a-f]{64}", h) for h in identity[1:] + (event["source_sha256"],)):
        raise ValueError(f"{job}: missing or invalid digests")
    return identity, dict(job=job.name, source_sha256=event["source_sha256"], **metrics)


def leaderboard(jobs):
    entries = [read_job(job) for job in jobs]
    if len({identity for identity, _ in entries}) != 1:
        raise ValueError("compare only jobs with identical task, instance and seed panel")
    if len({row["job"] for _, row in entries}) != len(entries):
        raise ValueError("use a distinct job name for each entry")
    ranked, unqualified = [], []
    for _, row in entries:
        (ranked if row["qualified"] else unqualified).append(row)
    ranked.sort(key=lambda row: (rank_key(row), row["job"]))
    previous = None
    for i, row in enumerate(ranked, 1):
        key = rank_key(row)
        if key != previous:
            rank = i
        row["rank"] = rank
        previous = key
    digest, instance, panel, prompt = entries[0][0]
    return dict(task_digest=digest, instruction_sha256=prompt, instance_sha256=instance, panel_sha256=panel,
                ranked=ranked, unqualified=unqualified)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", nargs="+", type=Path)
    try:
        print(json.dumps(leaderboard(parser.parse_args().jobs), indent=2, allow_nan=False))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))
