"""Regrade one trial per FM-Bench task and average the five task percentages."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]
import task_conventions as tc
from benchmark_tools.direct_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from game_schemas import load_schema
from grade import grade
from instance_schema import SCENARIOS
from metric_rules import validate_metrics
from write_task_results import classify

SUITE = "fm-bench-exam"
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
TASKS = {row["name"]: tc.task_dir(row["name"]) for row in PLAN["tasks"]}
if len(PLAN["tasks"]) != 5 or len(TASKS) != 5:
    raise ValueError("FM-Bench requires five distinct tasks")
ATTEMPTS = 1
load_schema("fm_bench")


def read(path):
    return json.loads(path.read_bytes())


def _regrade(trial, result, instance):
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    if not rewards or rewards.get("infra_error") or rewards.get("grader_error") or not rewards.get("result_valid", True):
        return None
    status, _, over = classify(trial, result, rewards)
    if status == "not_a_result" or not audit_complete(trial):
        return None
    verdict = grade(read(trial / "artifacts/data/final.json"), instance, validate_metrics)
    value = verdict["primary_score"]
    if (not verdict["result_valid"] or rewards.get("primary_score") != value
            or rewards.get("success") != verdict["success"] or not math.isfinite(value)):
        raise ValueError("verifier result does not match the sealed episode")
    if over and "ended_session_end" not in rewards:
        return 0.0
    return 100 * verdict["native_metrics"]["reference_reward"]


def score(jobs, attempts=ATTEMPTS):
    jobs = consistent_jobs(jobs)
    if attempts != ATTEMPTS:
        raise ValueError("FM-Bench accepts exactly one trial per task")
    if len({job.resolve() for job in jobs}) != len(jobs):
        raise ValueError("duplicate job")
    expected = {name: tc.digest(task) for name, task in TASKS.items()}
    instances = {name: read(task / "tests/instance.json") for name, task in TASKS.items()}
    for name, task in TASKS.items():
        if expected[name] != (task / "DIGEST").read_text().strip():
            raise ValueError("stale local task digest")
    agent = None
    seen = set()
    scheduled = set()
    points = {}
    for job in jobs:
        locks = {}
        for lock in read(job / "lock.json")["trials"]:
            task = lock["task"]
            name = task["name"]
            if name not in expected or exam_digest(task, TASKS[name]) != expected[name]:
                raise ValueError("job from another task or edition")
            if name in scheduled:
                raise ValueError("duplicate task in jobs")
            scheduled.add(name)
            if agent is None:
                agent = lock["agent"]
            if agent != lock["agent"]:
                raise ValueError("agent profiles differ")
            locks[name] = task

        for path in sorted(job.glob("*/result.json")):
            trial = path.parent
            entry = read(trial / "lock.json")
            result = read(path)
            identity = result.get("id") or trial.name
            name = result["task_name"].split("/")[-1]
            if (name not in locks or entry["task"] != locks.pop(name) or entry["agent"] != agent
                    or identity in seen):
                raise ValueError("duplicate or mismatched trial")
            seen.add(identity)
            value = _regrade(trial, result, instances[name])
            if value is not None:
                points[name] = value

    complete = len(points) == len(TASKS)
    tasks = {}
    for name, instance in instances.items():
        family = instance["family"]
        value = points.get(name)
        tasks[name] = {"family": family, "reference": SCENARIOS[family].reference,
                       "weight": 1 / len(TASKS), "graded": int(value is not None),
                       "attempt_scores": [] if value is None else [value],
                       "score_100": round(value, 2) if value is not None else None}
    return {"suite": SUITE, "version": PLAN["version"], "planned": len(TASKS),
            "graded": len(points), "complete": complete, "tasks": tasks,
            "score_100": round(mean(points.values()), 2) if complete else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", nargs="+", type=Path)
    parser.add_argument("--attempts", type=int, choices=(ATTEMPTS,), default=ATTEMPTS,
                        help="one trial per task for both the exam and acceptance checks")
    args = parser.parse_args()
    print(json.dumps(score(args.jobs, args.attempts), indent=2))
