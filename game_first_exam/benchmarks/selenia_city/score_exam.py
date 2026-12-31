"""Score one Selenia City exam across disjoint Harbor jobs."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from statistics import mean
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]
from config_schema import validate_instance, validate_suite
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
import task_conventions as tc
from benchmark_tools.exam_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from write_task_results import classify, load_json

SUITE = "selenia-city-exam"
TASKS = ROOT / "game_first_exam/tasks"
ATTEMPTS = 1
WEIGHTS = {"balance": 20, "expansion": 40, "transfer": 40}
SCHEMA = load_schema("selenia_city")
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
validate_suite(PLAN)
QUESTIONS = {row["name"]: row["family"] for row in PLAN["tasks"]}
if Counter(QUESTIONS.values()) != {"balance": 3, "expansion": 5, "transfer": 5}:
    raise ValueError("Unexpected Selenia City exam schedule")


def frozen_instance(task, family):
    instance = json.loads((tc.task_dir(task, TASKS) / "tests/instance.json").read_bytes())
    validate_instance(instance)
    if instance["benchmark"] != SCHEMA.BENCHMARK or instance["family"] != family:
        raise ValueError(f"{task}: map does not match the frozen exam")
    return instance


INSTANCES = {name: frozen_instance(name, family) for name, family in QUESTIONS.items()}
if len({item["scenario_sha256"] for item in INSTANCES.values()}) != len(QUESTIONS):
    raise ValueError("Duplicate Selenia City map")
TARGETS = {name: SCHEMA.SCENARIOS[item["env_id"]][2] for name, item in INSTANCES.items()}


def verified_metrics(task, trial, rewards):
    """Bind the verifier's points and Harbor result to this map's sealed final state."""
    final = load_json(trial / "artifacts/data/final.json")
    report = load_json(trial / "verifier/metrics.json")
    if not final or not report:
        return {}
    verified = grade(final, INSTANCES[task], validate_metrics)
    if not verified["result_valid"]:
        return {}
    if report != verified or any(rewards.get(k) != verified[k] for k in ("primary_score", "return", "steps")):
        raise ValueError(f"{task}: verifier or Harbor result disagrees with the final state")
    return verified["native_metrics"]


def fraction(task, metrics, rewards, trial, status):
    value = metrics.get("native_score")
    if type(value) is not int or value < 0:
        return None
    if status == "fail" and "ended_session_end" not in rewards:
        if load_json(trial / "gateway/totals.json").get("over_token_budget"):
            return 0
    return min(1, value / TARGETS[task])


def check_binding(task):
    """Reject trials from another edition, including tasks with reused names."""
    name = task["name"]
    if name not in QUESTIONS:
        raise ValueError("Task is outside the current exam")
    original = tc.task_dir(name, TASKS)
    expected = tc.digest(original)
    if expected != (original / "DIGEST").read_text().strip():
        raise ValueError(f"{name}: stale digest")

    if exam_digest(task, original) != expected:
        raise ValueError(f"{name}: trial from another edition or task package")


def score(jobs):
    jobs = consistent_jobs(jobs)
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
            locked[key] = entry
            counts[key] += 1
            if counts[key] > ATTEMPTS:
                raise ValueError("More attempts than the frozen schedule")
        for path in sorted(job.glob("*/result.json")):
            entry = json.loads((path.parent / "lock.json").read_bytes())
            task = entry["task"]["name"]
            if locked.pop(task, None) != entry:
                raise ValueError("Trial does not match the job lock")
            result = json.loads(path.read_bytes())
            recorded = result["config"]["agent"]
            if any(recorded.get(k) != agent.get(k) for k in ("name", "model_name")):
                raise ValueError(f"{task}: agent or model differs from the job lock")
            trial_id = result.get("id") or path.parent.name
            if trial_id in trial_ids or result["task_name"].split("/")[-1] != task:
                raise ValueError("Duplicate or mismatched trial")
            trial_ids.add(trial_id)
            trial = path.parent
            rewards = (result.get("verifier_result") or {}).get("rewards") or {}
            if rewards.get("infra_error") or not rewards.get("result_valid"):
                continue
            status, _, _ = classify(trial, result, rewards)
            if status == "not_a_result" or not audit_complete(trial):
                continue
            metrics = verified_metrics(task, trial, rewards)
            value = fraction(task, metrics, rewards, trial, status)
            if value is not None:
                points[task].append(value)
    groups = defaultdict(list)
    for task, group in QUESTIONS.items():
        if len(points[task]) == ATTEMPTS:
            groups[group].append(mean(points[task]))
    complete = all(len(points[key]) == ATTEMPTS for key in QUESTIONS)
    if set(QUESTIONS.values()) != set(WEIGHTS) or not math.isclose(sum(WEIGHTS.values()), 100):
        raise ValueError("Manifest and rubric disagree")
    total = sum(weight * mean(groups[group]) for group, weight in WEIGHTS.items()) if complete else None
    return {"suite": SUITE, "version": PLAN["version"], "complete": complete,
            "score_100": round(total, 1) if complete else None,
            "planned": len(QUESTIONS) * ATTEMPTS, "graded": sum(map(len, points.values())),
            "missing": {k: ATTEMPTS - len(points[k]) for k in QUESTIONS if len(points[k]) < ATTEMPTS}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    print(json.dumps(score(parser.parse_args().jobs), indent=2))
