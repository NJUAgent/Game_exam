"""Score three independent Harbor rounds with the frozen QWOP exam rubric."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]

import task_conventions as tc
from benchmark_tools.exam_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from config_schema import validate_instance
from game_schemas import load_schema
from grade import grade
from instance_schema import EVENTS
from metric_rules import validate_metrics
from write_task_results import classify, load_json

SUITE = "qwop-exam"
ATTEMPTS = 3
TASKS = ROOT / "game_first_exam/tasks"
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
QUESTIONS = {row["name"]: row["family"] for row in PLAN["tasks"]}


def frozen_instances():
    load_schema("qwop")
    if (PLAN["version"] != "3.0.3" or PLAN["name"] != "games-qwop-exam-v3.0.3"
            or len(PLAN["tasks"]) != len(EVENTS) or set(QUESTIONS.values()) != set(EVENTS)
            or sum(event.weight for event in EVENTS.values()) != 100):
        raise ValueError("QWOP suite and scoring rules disagree")
    instances = {}
    for row in PLAN["tasks"]:
        name, family = row["name"], row["family"]
        if row["benchmark"] != "qwop" or name != f"qwop-{family}-i01-standard":
            raise ValueError("unexpected QWOP task")
        task = tc.task_dir(name, TASKS)
        instance = json.loads((task / "tests/instance.json").read_bytes())
        validate_instance(instance)
        if (instance["family"] != family or instance["benchmark"] != "qwop"
                or instance != json.loads((task / "environment/sim/instance.json").read_bytes())
                or tc.digest(task) != (task / "DIGEST").read_text().strip()):
            raise ValueError(f"{name}: inconsistent frozen task")
        instances[name] = instance
    return instances


def trial_points(trial, result, instance):
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    if not rewards.get("result_valid") or rewards.get("infra_error") or rewards.get("grader_error"):
        return None
    status, _, over = classify(trial, result, rewards)
    if status == "not_a_result" or not audit_complete(trial):
        return None
    final = load_json(trial / "artifacts/data/final.json") or load_json(trial / "verifier/final.json")
    if not final:
        return None
    checked = grade(final, instance, validate_metrics)
    if not checked["result_valid"]:
        return None
    reported = load_json(trial / "verifier/metrics.json")
    if reported and reported.get("native_metrics") != checked["native_metrics"]:
        raise ValueError(f"{trial.name}: sealed metrics disagree with verifier")
    if any(rewards.get(key) != checked[key] for key in ("success", "primary_score", "steps", "return")):
        raise ValueError(f"{trial.name}: inconsistent verifier result")
    if over and "ended_session_end" not in rewards:
        return 0.0
    return checked["primary_score"]


def score(jobs):
    jobs = consistent_jobs(jobs)
    instances = frozen_instances()
    digests = {name: (tc.task_dir(name, TASKS) / "DIGEST").read_text().strip() for name in instances}
    if len({job.resolve() for job in jobs}) != len(jobs):
        raise ValueError("Repeated job directory")
    agent = None
    counts = Counter()
    trial_ids = set()
    points = defaultdict(list)
    for job in jobs:
        locked = {}
        for entry in json.loads((job / "lock.json").read_bytes())["trials"]:
            task = entry["task"]
            name = task["name"]
            if name not in digests or exam_digest(task) != digests[name]:
                raise ValueError(f"{name}: unknown task or wrong edition")
            if agent is None:
                agent = entry["agent"]
            if not agent or agent != entry["agent"] or name in locked:
                raise ValueError("Each round needs the same agent and at most one trial per task")
            locked[name] = entry
            counts[name] += 1
            if counts[name] > ATTEMPTS:
                raise ValueError("Attempt limit exceeded")
        for path in sorted(job.glob("*/result.json")):
            trial = path.parent
            entry = json.loads((trial / "lock.json").read_bytes())
            name = entry["task"]["name"]
            if name not in locked or entry["agent"] != agent or entry != locked[name]:
                raise ValueError("Trial does not match job lock")
            del locked[name]
            result = json.loads(path.read_bytes())
            trial_id = result["id"]
            if not trial_id or trial_id in trial_ids or result["task_name"].split("/")[-1] != name:
                raise ValueError("Duplicate or mismatched trial")
            trial_ids.add(trial_id)
            value = trial_points(trial, result, instances[name])
            if value is not None:
                points[name].append(value)

    missing = {n: ATTEMPTS - len(points[n]) for n in QUESTIONS if len(points[n]) < ATTEMPTS}
    grades = {n: mean(points[n]) for n in QUESTIONS if n not in missing}
    tiers = {EVENTS[family].difficulty: round(grades[n], 2) if n in grades else None
             for n, family in QUESTIONS.items()}
    total = None if missing else sum(EVENTS[QUESTIONS[n]].weight * value for n, value in grades.items()) / 100
    return {
        "suite": SUITE, "version": PLAN["version"], "complete": not missing,
        "score_100": round(total, 2) if total is not None else None,
        "difficulty_100": tiers, "task_100": {n: round(v, 2) for n, v in grades.items()},
        "planned": len(QUESTIONS) * ATTEMPTS, "graded": sum(map(len, points.values())), "missing": missing,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    print(json.dumps(score(parser.parse_args().jobs), indent=2, allow_nan=False))
