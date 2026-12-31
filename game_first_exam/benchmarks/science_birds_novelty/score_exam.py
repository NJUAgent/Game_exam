"""Preview a frozen exam across independent Harbor jobs. Missing grades have no total."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import task_conventions as tc
from benchmark_tools.exam_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from write_task_results import classify, load_json

SUITE = "science-birds-novelty-exam"
TASKS = ROOT / "game_first_exam/tasks"
ATTEMPTS = 3
WEIGHTS = {'novelty': 100}
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
QUESTIONS = {row["name"]: row["family"] for row in PLAN["tasks"]}


def number(value):
    return type(value) in (float, int) and math.isfinite(value)



def fraction(task, metrics, rewards, trial, status):
    state, score = metrics.get("native_state"), metrics.get("native_level_score")
    if state not in ("PLAYING", "WON", "LOST") or type(score) is not int or score < 0:
        return None
    return 1 if state == "WON" else .4 * min(1, score / 10000)


def check_binding(task):
    """Validate the current edition, including any private inputs frozen at preparation time."""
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
            locked[key] = entry["task"]["digest"]
            counts[key] += 1
            if counts[key] > ATTEMPTS:
                raise ValueError("More attempts than the frozen schedule")
        for path in sorted(job.glob("*/result.json")):
            entry = json.loads((path.parent / "lock.json").read_bytes())
            task = entry["task"]["name"]
            if agent != entry["agent"] or locked.pop(task, None) != entry["task"]["digest"]:
                raise ValueError("Trial does not match the job lock")
            result = json.loads(path.read_bytes())
            trial_id = result.get("id") or path.parent.name
            if trial_id in trial_ids or result["task_name"].split("/")[-1] != task:
                raise ValueError("Duplicate or mismatched trial")
            trial_ids.add(trial_id)
            trial = path.parent
            rewards = (result.get("verifier_result") or {}).get("rewards") or {}
            if not rewards or rewards.get("infra_error") or not rewards.get("result_valid", True):
                continue
            final = load_json(trial / "artifacts/data/final.json") or load_json(trial / "verifier/final.json")
            metrics = load_json(trial / "verifier/metrics.json").get("native_metrics", final.get("metrics")) or {}
            status, _, _ = classify(trial, result, rewards)
            if status == "not_a_result" or not audit_complete(trial):
                continue
            disqualified = (status == "fail" and load_json(trial / "gateway/totals.json").get("over_token_budget")
                            and "ended_session_end" not in rewards)
            value = 0 if disqualified else fraction(task, metrics, rewards, trial, status)
            if number(value) and 0 <= value <= 1:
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
