"""Grade three independent Harbor rounds using the frozen Powderworld instances."""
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
from instance_schema import GOALS
from metric_rules import validate_metrics
from write_task_results import classify, load_json

SUITE = "powderworld-exam"
TASKS = ROOT / "game_first_exam/tasks"
ATTEMPTS = 3
TIERS = {
    "easy": ("plant-gas-burn",),
    "medium": ("build-kangaroo-bridge", "make-plant-spread-wood"),
    "hard": ("preserve-ice", "water-move"),
}
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
QUESTIONS = {row["name"]: row["family"] for row in PLAN["tasks"]}


def frozen_instances():
    load_schema("powderworld")
    if (len(PLAN["tasks"]) != 15 or Counter(QUESTIONS.values()) != Counter({f: 3 for f in GOALS})
            or Counter(f for group in TIERS.values() for f in group) != Counter(GOALS.keys())):
        raise ValueError("Manifest and rubric disagree")
    instances = {}
    for name, family in QUESTIONS.items():
        path = tc.task_dir(name, TASKS)
        spec = json.loads((path / "tests/instance.json").read_bytes())
        validate_instance(spec)
        if spec["family"] != family:
            raise ValueError(f"{name}: wrong family")
        instances[name] = spec
    return instances


def percentage(cells, calibration):
    low, high = calibration["baseline"], calibration["reference"]
    return 100 * min(1, max(0, (sum(cells) - low) / (high - low)))


def check_binding(task):
    name = task["name"]
    if name not in QUESTIONS:
        raise ValueError("Task is outside the current exam")
    original = tc.task_dir(name, TASKS)
    expected = tc.digest(original)
    if expected != (original / "DIGEST").read_text().strip():
        raise ValueError(f"{name}: stale digest")
    if exam_digest(task, original) != expected:
        raise ValueError(f"{name}: trial from another edition or task package")


def trial_points(trial, result, instance):
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    if not rewards or rewards.get("infra_error") or not rewards.get("result_valid", True):
        return None
    status, _, over = classify(trial, result, rewards)
    if status == "not_a_result" or not audit_complete(trial):
        return None
    final = load_json(trial / "artifacts/data/final.json") or load_json(trial / "verifier/final.json")
    if not final:
        return None
    verified = grade(final, instance, validate_metrics)
    if not verified["result_valid"]:
        return None
    reported = load_json(trial / "verifier/metrics.json")
    if reported and reported.get("native_metrics") != verified["native_metrics"]:
        raise ValueError(f"{trial.name}: verifier and sealed evidence disagree")
    for key in ("success", "primary_score", "steps", "return"):
        if key in rewards and rewards[key] != verified[key]:
            raise ValueError(f"{trial.name}: conflicting {key}")
    if over and "ended_session_end" not in rewards:
        return 0.0
    return percentage(verified["native_metrics"]["target_cells"], instance["calibration"])


def score(jobs):
    jobs = consistent_jobs(jobs)
    instances = frozen_instances()
    agent = None
    trial_ids = set()
    counts = Counter()
    points = defaultdict(list)
    if len({job.resolve() for job in jobs}) != len(jobs):
        raise ValueError("A job can only be used once")
    for job in jobs:
        locked = {}
        for entry in json.loads((job / "lock.json").read_bytes())["trials"]:
            key = entry["task"]["name"]
            if agent is None:
                agent = entry["agent"]
            if agent != entry["agent"] or key in locked:
                raise ValueError("Expected the same agent and one trial per task in each job")
            check_binding(entry["task"])
            locked[key] = entry["task"]["digest"]
            counts[key] += 1
            if counts[key] > ATTEMPTS:
                raise ValueError("More attempts than the frozen schedule")
        for path in sorted(job.glob("*/result.json")):
            trial = path.parent
            entry = json.loads((trial / "lock.json").read_bytes())
            task = entry["task"]["name"]
            if agent != entry["agent"] or locked.pop(task, None) != entry["task"]["digest"]:
                raise ValueError("Trial does not match the job lock")
            result = json.loads(path.read_bytes())
            trial_id = result.get("id") or trial.name
            if trial_id in trial_ids or result["task_name"].split("/")[-1] != task:
                raise ValueError("Duplicate or mismatched trial")
            trial_ids.add(trial_id)
            value = trial_points(trial, result, instances[task])
            if value is not None:
                points[task].append(value)

    missing = {name: ATTEMPTS - len(points[name]) for name in QUESTIONS if len(points[name]) < ATTEMPTS}
    by_task = {name: mean(points[name]) for name in QUESTIONS if name not in missing}
    by_family = {}
    for family in GOALS:
        names = [name for name, group in QUESTIONS.items() if group == family]
        if all(n in by_task for n in names):
            by_family[family] = mean(by_task[n] for n in names)
    tiers = {tier: round(mean(by_family[f] for f in families), 2) if all(f in by_family for f in families) else None
             for tier, families in TIERS.items()}
    return {
        "suite": SUITE, "version": PLAN["version"], "complete": not missing,
        "score_100": round(mean(by_family.values()), 1) if not missing else None,
        "difficulty_100": tiers, "family_100": {f: round(v, 2) for f, v in by_family.items()},
        "task_100": {n: round(v, 2) for n, v in by_task.items()},
        "planned": len(QUESTIONS) * ATTEMPTS, "graded": sum(map(len, points.values())), "missing": missing,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    print(json.dumps(score(parser.parse_args().jobs), indent=2))
