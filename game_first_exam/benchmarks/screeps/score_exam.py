"""Regrade frozen Screeps runs and report 15/35/50 only for a complete exam."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean
import sys
import hashlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]
import task_conventions as tc
from benchmark_tools.exam_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
from write_task_results import classify

from instance_schema import CHECK_TICK, checkpoint_met, targets
from run_exam import (ATTEMPTS, PACKAGES, PLAN, QUESTIONS, SUITE, TASKS, VARIANTS,
                      commitment, selection)

WEIGHTS = {"expand": 15, "coordinate": 35, "allocate": 50}


def check_binding(task):
    name = task["name"]
    if name not in PACKAGES:
        raise ValueError("Task is outside the current exam")
    original = tc.task_dir(name, TASKS)
    expected = tc.digest(original)
    if expected != (original / "DIGEST").read_text().strip():
        raise ValueError(f"{name}: stale digest")
    if exam_digest(task, original) != expected:
        raise ValueError(f"{name}: trial from another edition or task package")
    instance = json.loads((original / "tests/instance.json").read_bytes())
    if instance["family"] != PACKAGES[name] or instance["benchmark"] != "screeps":
        raise ValueError(f"{name}: instance outside the frozen family")
    return instance


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def verify_history(folder, instance, final):
    """Bind the public dispatch and checkpoint to the native state at each step."""
    m = final["metrics"]
    goal = targets(instance["env_id"], m["assignment"])
    events = [json.loads(line) for line in (folder / "episode.jsonl").read_bytes().splitlines()]
    if (not events or events[0] != {"event": "start", "instance_sha256": final["instance_sha256"]}
            or canonical(events[-1]) != canonical({"event": "final", **final})):
        raise ValueError("missing or mismatched episode boundaries")
    steps = [e for e in events if e["event"] == "step"]
    if len(steps) != final["steps"]:
        raise ValueError("inconsistent episode length")
    sealed = None
    with (folder / "room.jsonl").open(encoding="utf-8") as log:
        for tick, (event, line) in enumerate(zip([None, *steps], log, strict=True)):
            state = json.loads(line)["state"]
            expected = instance["initial_state_sha256"] if tick == 0 else event["state_sha256"]
            if (hashlib.sha256(canonical(state)).hexdigest() != expected
                    or state["ticks"] != tick or (tick and event["step"] != tick)):
                raise ValueError("native tick or digest mismatch")
            order = goal if goal["id"] and tick >= goal["issued_at"] else None
            if canonical(state.get("order")) != canonical(order):
                raise ValueError("wrong assignment or issue tick")
            if goal["checkpoint"] and tick == CHECK_TICK:
                sealed = {key: state[key] for key in ("ticks", "delivered", "upgraded", "built")}
            if canonical(state.get("checkpoint")) != canonical(sealed):
                raise ValueError("missing or changed checkpoint")
    for key in ("delivered", "upgraded", "built", "controller_level", "controller_progress",
                "ticks_to_level_2", "order", "checkpoint"):
        if canonical(state.get(key)) != canonical(m.get(key)):
            raise ValueError("native final counters disagree")


def regrade(trial, instance, rewards, task, schedule):
    """Use the sealed sim ledger. A reported fraction alone is insufficient."""
    folder = trial / "artifacts/data"
    final = json.loads((folder / "final.json").read_bytes())
    checked = grade(final, instance, validate_metrics)
    if not checked["result_valid"]:
        raise ValueError("invalid native result")
    m = checked["native_metrics"]
    turn = m["round"]
    if (m["plan_sha256"] != commitment(schedule)
            or selection(schedule, turn).get(task) != m["assignment"]):
        raise ValueError("result outside the precommitted round")
    verify_history(folder, instance, final)
    for key in ("success", "primary_score", "steps", "return"):
        if type(rewards.get(key)) not in (int, float) or rewards[key] != checked[key]:
            raise ValueError(f"verifier disagrees with live evidence on {key}")
    recorded = json.loads((trial / "verifier/metrics.json").read_bytes())
    if not isinstance(recorded, dict) or any(canonical(recorded.get(k)) != canonical(checked[k]) for k in (
            "native_metrics", "primary_score", "primary_metric", "success", "steps", "return", "reason")):
        raise ValueError("verifier metrics disagree with live evidence")
    return turn, checked["primary_score"], m


def summary(values, planned):
    wins = sum(v == 1 for v in values)
    return {"graded": len(values), "planned": planned, "successes": wins,
            "success_rate": wins / len(values) if values else None,
            "observed_mean_100": round(100 * mean(values), 3) if values else None}


def score(jobs, schedule):
    jobs = consistent_jobs(jobs)
    digest = commitment(schedule)
    load_schema("screeps")
    if (Counter(QUESTIONS.values()) != {group: 3 for group in WEIGHTS}
            or len(PLAN["tasks"]) != len(PACKAGES) or sum(WEIGHTS.values()) != 100):
        raise ValueError("Manifest and rubric disagree")
    agent = None
    trial_ids = set()
    slots = defaultdict(dict)
    details = []
    excluded = []
    if len({job.resolve() for job in jobs}) != len(jobs):
        raise ValueError("A job can only be used once")
    for job in jobs:
        locked = {}
        job_round = None
        for entry in json.loads((job / "lock.json").read_bytes())["trials"]:
            key = entry["task"]["name"]
            if agent is None:
                agent = entry["agent"]
            if agent != entry["agent"] or key in locked:
                raise ValueError("Expected the same agent and one trial per task in each job")
            locked[key] = (entry["task"]["digest"], check_binding(entry["task"]))
        for path in sorted(job.glob("*/result.json")):
            trial = path.parent
            entry = json.loads((trial / "lock.json").read_bytes())
            task = entry["task"]["name"]
            if agent != entry["agent"] or task not in locked or locked[task][0] != entry["task"]["digest"]:
                raise ValueError("Trial does not match the job lock")
            _, instance = locked.pop(task)
            result = json.loads(path.read_bytes())
            trial_id = result.get("id") or trial.name
            if trial_id in trial_ids or result["task_name"].split("/")[-1] != task:
                raise ValueError("Duplicate or mismatched trial")
            trial_ids.add(trial_id)
            rewards = (result.get("verifier_result") or {}).get("rewards") or {}
            status, _, over = classify(trial, result, rewards)
            if (status == "not_a_result" or rewards.get("result_valid") != 1
                    or rewards.get("infra_error") or rewards.get("grader_error")):
                excluded.append({"task": task, "trial": trial.name, "reason": "not_a_result"})
                continue
            if not audit_complete(trial):
                excluded.append({"task": task, "trial": trial.name, "reason": "incomplete_evidence"})
                continue
            try:
                turn, value, metrics = regrade(trial, instance, rewards, task, schedule)
            except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
                excluded.append({"task": task, "trial": trial.name, "reason": "invalid_evidence"})
                continue
            if status == "fail" and over and "ended_session_end" not in rewards:
                value = 0
            question = "D4" if task in VARIANTS else task
            if turn in slots[question]:
                raise ValueError(f"{question}: duplicate valid attempts in round {turn}")
            if job_round is not None and turn != job_round:
                raise ValueError("a job cannot mix rounds")
            job_round = turn
            slots[question][turn] = value
            room = instance["env_id"]
            goal = targets(room, metrics["assignment"])
            details.append({"room": room, "question": question, "round": turn,
                            "assignment": metrics["assignment"], "order": metrics["order"],
                            "checkpoint": metrics["checkpoint"],
                            "checkpoint_met": (checkpoint_met(goal, metrics["checkpoint"])
                                               if goal["checkpoint"] else None),
                            "score_100": round(value * 100, 3), "steps": metrics["native_ticks"]})
        for task in locked:
            excluded.append({"task": task, "job": job.name, "reason": "missing_result"})

    points = {k: [v for _, v in sorted(slots[k].items())] for k in QUESTIONS}
    missing = {k: ATTEMPTS - len(points[k]) for k in QUESTIONS if len(points[k]) < ATTEMPTS}
    questions = {k: {**summary(points[k], ATTEMPTS), "family": family,
                     "scores_100": [round(v * 100, 3) for v in points[k]]}
                 for k, family in QUESTIONS.items()}
    families = {}
    total = 0
    for group, weight in WEIGHTS.items():
        keys = [k for k, family in QUESTIONS.items() if family == group]
        values = [v for k in keys for v in points[k]]
        families[group] = {**summary(values, len(keys) * ATTEMPTS), "weight": weight}
        if not missing:
            total += weight * mean(mean(points[k]) for k in keys)
    missing_rounds = {k: [r for r in range(1, ATTEMPTS + 1) if r not in slots[k]] for k in missing}
    return {"plan_sha256": digest, "trials": details, "missing_rounds": missing_rounds,
            "suite": SUITE, "version": PLAN["version"], "complete": not missing,
            "score_100": None if missing else round(total, 1),
            "planned": len(QUESTIONS) * ATTEMPTS, "graded": sum(map(len, points.values())),
            "missing": missing, "excluded": excluded, "questions": questions, "families": families}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    parser.add_argument("--plan", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(score(args.jobs, json.loads(args.plan.read_bytes())), indent=2, allow_nan=False))
