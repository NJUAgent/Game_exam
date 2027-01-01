"""Report a single MazeBench run or a separate three-run repeat experiment."""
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
from instance_schema import ROOMS
from metric_rules import validate_metrics
from write_task_results import classify

SUITE = "mazebench-exam"
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
QUESTION, = PLAN["tasks"]
TASK = tc.task_dir(QUESTION["name"])
TOKEN_BUDGET = 200_000_000
USD_BUDGET = 2_000
load_schema(QUESTION["benchmark"])


def read(path):
    return json.loads(path.read_bytes())


def budget_views(usage, points):
    """Only a complete run inside a budget has a known score at that budget."""
    counts = (usage.get("n_input_tokens"), usage.get("n_output_tokens"))
    # Harbor includes cached prompt tokens in n_input_tokens.
    tokens = sum(counts) if all(type(n) is int and n >= 0 for n in counts) else None
    cost = usage.get("cost_usd")
    if type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0:
        cost = None
    return {"total_tokens": tokens, "cost_usd": cost,
            "score_at_200m_tokens": points if tokens is not None and tokens <= TOKEN_BUDGET else None,
            "score_at_2000_usd": points if cost is not None and cost <= USD_BUDGET else None}


def score(jobs, *, attempts=1):
    jobs = consistent_jobs(jobs)
    expected = tc.digest(TASK)
    if expected != (TASK / "DIGEST").read_text().strip():
        raise ValueError("stale local task digest")
    instance = read(TASK / "tests/instance.json")
    if attempts not in (1, 3) or len(jobs) > attempts or len(set(job.resolve() for job in jobs)) != len(jobs):
        raise ValueError("expected one job or up to three distinct jobs with --attempts 3")
    agent = None
    seen, points, runs = set(), [], []
    for job in jobs:
        lock, = read(job / "lock.json")["trials"]
        task = lock["task"]
        if task["name"] != TASK.name or exam_digest(task, TASK) != expected:
            raise ValueError("job from another task or edition")
        if agent is None:
            agent = lock["agent"]
        if agent != lock["agent"]:
            raise ValueError("agent profiles differ")
        results = list(job.glob("*/result.json"))
        if not results:
            continue
        path, = results
        trial = path.parent
        entry = read(trial / "lock.json")
        result = read(path)
        identity = result.get("id") or trial.name
        if (entry["task"] != task or entry["agent"] != agent or identity in seen
                or result["task_name"].split("/")[-1] != TASK.name):
            raise ValueError("duplicate or mismatched trial")
        seen.add(identity)
        rewards = (result.get("verifier_result") or {}).get("rewards") or {}
        if not rewards or rewards.get("infra_error") or not rewards.get("result_valid", True):
            continue
        status, _, over = classify(trial, result, rewards)
        if status == "not_a_result" or not audit_complete(trial):
            continue
        final = read(trial / "artifacts/data/final.json")
        verdict = grade(final, instance, validate_metrics)
        value = verdict["primary_score"]
        if (not verdict["result_valid"] or rewards.get("primary_score") != value
                or rewards.get("success") != verdict["success"] or not math.isfinite(value)):
            raise ValueError("verifier result does not match the sealed episode")
        points.append(0.0 if over and "ended_session_end" not in rewards else float(value))
        native = verdict["native_metrics"]
        runs.append({"trial": identity, "gems_collected": native["gems_collected"],
                     "rooms_visited": native["rooms_visited"],
                     "exploration_pct": 100 * native["rooms_visited"] / ROOMS,
                     "actions": native["action_count"], "elapsed_seconds": final["elapsed_seconds"],
                     **budget_views(result.get("agent_result") or {}, points[-1])})
    complete = len(points) == attempts
    return {"suite": SUITE, "version": PLAN["version"], "planned": attempts, "runs": runs,
            "graded": len(points), "complete": complete, "attempt_scores": points,
            "score_100": round(mean(points), 2) if complete else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", nargs="+", type=Path)
    parser.add_argument("--attempts", type=int, choices=(1, 3), default=1)
    args = parser.parse_args()
    print(json.dumps(score(args.jobs, attempts=args.attempts), indent=2))
