"""Report three independent Catan controllers, keeping infrastructure failures separate."""
import argparse
import hashlib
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
from benchmark_tools.exam_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from instance_schema import GROUPS, MATCHES, PER_GROUP, WEIGHTS_PCT
from metric_rules import COUNTS, SUMMARY, check_summary, grade_rows, number
from write_task_results import classify

SUITE = "catan-exam"
TASKS = ROOT / "game_first_exam/tasks"
ATTEMPTS = 3
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
QUESTION, = PLAN["tasks"]
NAME = QUESTION["name"]


def checked_score(trial, rewards, instance):
    check_summary(rewards)
    total = rewards["exam_score"]
    if (rewards.get("steps") != MATCHES or rewards.get("result_valid") != 1
            or rewards.get("success") != int(rewards["wins"] == MATCHES)
            or any(not number(rewards.get(k)) or not math.isclose(rewards[k], total, abs_tol=1e-10)
                   for k in ("primary_score", "return"))):
        raise ValueError("Score disagrees with verified match outcomes")
    # Check collected native rows against the Harbor verdict when retaining the job's artifacts.
    rows = trial / "artifacts/evidence/results.jsonl"
    if rows.is_file():
        raw = rows.read_bytes()
        derived = grade_rows(instance, [json.loads(line) for line in raw.splitlines()])
        if any(derived[k] != rewards[k] for k in SUMMARY):
            raise ValueError("Collected games disagree with the verdict")
        metrics = trial / "verifier/metrics.json"
        if metrics.is_file():
            native = json.loads(metrics.read_bytes())["native_metrics"]
            if native != dict(derived, evidence_sha256=hashlib.sha256(raw).hexdigest()):
                raise ValueError("Evidence differs from verifier records")
    return total


def aggregate(rows, prefix, count):
    if not rows:
        return None
    counts = {k: int(sum(r[prefix + k] for r in rows)) for k in COUNTS}
    matches = count * len(rows)
    return {**counts, "matches": matches, "win_rate": counts["wins"] / matches,
            "mean_score": mean(r[prefix + "score" if prefix else "exam_score"] for r in rows)}


def score(jobs):
    jobs = consistent_jobs(jobs)
    original = tc.task_dir(NAME, TASKS)
    digest = tc.digest(original)
    if digest != (original / "DIGEST").read_text().strip():
        raise ValueError("Stale task digest")
    instance = json.loads((original / "tests/instance.json").read_bytes())
    if len({job.resolve() for job in jobs}) != len(jobs):
        raise ValueError("A job can only be used once")
    agent = None
    seen = set()
    attempts, void, rows = [], [], []
    for job in jobs:
        entries = json.loads((job / "lock.json").read_bytes())["trials"]
        if len(entries) != 1:
            raise ValueError("Expected one independent Catan controller per job")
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
                or trial_id in seen):
            raise ValueError("Duplicate or mismatched trial")
        seen.add(trial_id)
        rewards = (result.get("verifier_result") or {}).get("rewards") or {}
        status, reason, over = classify(trial, result, rewards)
        if (status == "not_a_result" or not rewards or rewards.get("infra_error")
                or rewards.get("grader_error") or rewards.get("result_valid") == 0):
            void.append({"job": job.name, "trial_id": trial_id, "reason": reason or "invalid verifier result"})
            continue
        if not audit_complete(trial):
            void.append({"job": job.name, "trial_id": trial_id, "reason": "incomplete trial evidence"})
            continue
        if len(attempts) == ATTEMPTS:
            raise ValueError("More than three graded submissions")
        total = checked_score(trial, rewards, instance)
        disqualified = bool(over and "ended_session_end" not in rewards)
        if not disqualified:
            rows.append(rewards)
        attempts.append({"trial_id": trial_id, "score_100": 0 if disqualified else total,
                         "disqualified": disqualified, "metrics": {k: rewards[k] for k in sorted(SUMMARY)}})
    missing = ATTEMPTS - len(attempts)
    return {
        "suite": SUITE, "version": PLAN["version"], "weights_pct": dict(WEIGHTS_PCT),
        "complete": missing == 0,
        "score_100": None if missing else round(mean(a["score_100"] for a in attempts), 1),
        "planned": ATTEMPTS, "graded": len(attempts), "missing": {NAME: missing} if missing else {},
        "void": void, "attempts": attempts, "observed": aggregate(rows, "", MATCHES),
        "by_opponent": {g: aggregate(rows, g + "_", PER_GROUP[g]) for g in GROUPS},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    print(json.dumps(score(parser.parse_args().jobs), indent=2, allow_nan=False))
