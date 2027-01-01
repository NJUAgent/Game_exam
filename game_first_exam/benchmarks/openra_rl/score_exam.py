"""Combine three valid independent OpenRA submissions. Keep void attempts visible."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc
from benchmark_tools.direct_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from instance_schema import GROUPS, SEEDS
from metric_rules import COUNTS, check_summary, number, summary_keys
from write_task_results import classify

SUITE = "openra-rl-exam"
TASKS = ROOT / "game_first_exam/tasks"
ATTEMPTS = 3
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
QUESTION, = PLAN["tasks"]
NAME = QUESTION["name"]
MATCHES = len(GROUPS) * len(SEEDS)


def checked_score(rewards):
    check_summary(rewards, GROUPS, len(SEEDS))
    total = rewards["exam_score"]
    if (rewards.get("steps") != MATCHES or rewards.get("result_valid") != 1
            or rewards.get("success") != int(rewards["wins"] == MATCHES)
            or any(not number(rewards.get(k)) or not math.isclose(rewards[k], total, abs_tol=1e-10)
                   for k in ("primary_score", "return"))):
        raise ValueError("Score does not match the nine verified matches")
    return total


def aggregate(rows, prefix, count):
    if not rows:
        return None
    counts = {k: int(sum(r[prefix + k] for r in rows)) for k in COUNTS}
    return {**counts, "matches": count * len(rows), "win_rate": counts["wins"] / (count * len(rows)),
            "mean_score": mean(r[prefix + "score" if prefix else "exam_score"] for r in rows)}


def score(jobs):
    jobs = consistent_jobs(jobs)
    original = tc.task_dir(NAME, TASKS)
    digest = tc.digest(original)
    if digest != (original / "DIGEST").read_text().strip():
        raise ValueError("Stale OpenRA task digest")
    if len({job.resolve() for job in jobs}) != len(jobs):
        raise ValueError("A job can only be used once")
    agent = None
    trial_ids = set()
    attempts = []
    void = []
    rows = []
    for job in jobs:
        entries = json.loads((job / "lock.json").read_bytes())["trials"]
        if len(entries) != 1:
            raise ValueError("Expected one controller trial per job")
        entry = entries[0]
        if agent is None:
            agent = entry["agent"]
        if (entry["agent"] != agent or entry["task"]["name"] != NAME
                or exam_digest(entry["task"], original) != digest):
            raise ValueError("Different agent, task or edition")
        paths = list(job.glob("*/result.json"))
        if not paths:
            void.append({"job": job.name, "reason": "missing trial result"})
            continue
        if len(paths) != 1:
            raise ValueError("Unexpected number of trial results")
        trial = paths[0].parent
        locked = json.loads((trial / "lock.json").read_bytes())
        result = json.loads(paths[0].read_bytes())
        trial_id = result.get("id") or trial.name
        if (locked["agent"] != agent or locked["task"]["name"] != NAME
                or locked["task"] != entry["task"] or result["task_name"].split("/")[-1] != NAME
                or trial_id in trial_ids):
            raise ValueError("Duplicate or mismatched trial")
        trial_ids.add(trial_id)
        rewards = (result.get("verifier_result") or {}).get("rewards") or {}
        status, reason, over = classify(trial, result, rewards)
        if (status == "not_a_result" or not rewards or rewards.get("infra_error")
                or rewards.get("grader_error") or rewards.get("result_valid") == 0):
            void.append({"job": job.name, "reason": reason or "invalid verifier result"})
            continue
        if not audit_complete(trial):
            void.append({"job": job.name, "trial_id": trial_id, "reason": "incomplete trial evidence"})
            continue
        if len(attempts) == ATTEMPTS:
            raise ValueError("More than three valid attempts")
        total = checked_score(rewards)
        disqualified = over and "ended_session_end" not in rewards
        if not disqualified:
            rows.append(rewards)
        attempts.append({"trial_id": trial_id, "score_100": 0 if disqualified else total,
                         "disqualified": disqualified,
                         "metrics": {k: rewards[k] for k in sorted(summary_keys(GROUPS))}})
    missing = ATTEMPTS - len(attempts)
    return {
        "suite": SUITE, "version": PLAN["version"], "complete": missing == 0,
        "score_100": None if missing else round(mean(a["score_100"] for a in attempts), 1),
        "planned": ATTEMPTS, "graded": len(attempts), "missing": {NAME: missing} if missing else {},
        "void": void, "attempts": attempts, "observed": aggregate(rows, "", MATCHES),
        "by_opponent": {g: aggregate(rows, g + "_", len(SEEDS)) for g in GROUPS},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    print(json.dumps(score(parser.parse_args().jobs), indent=2, allow_nan=False))
