"""Report all attempts and grade only a complete, frozen exam."""
import argparse
from collections import defaultdict, deque
import json
from pathlib import Path
from statistics import mean
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc
from benchmark_tools.direct_binding import consistent_jobs, exam_digest, model_matches
from game_schemas import load_schema
from native_grade import report_scores
from verify import checked_result, evidence_for
from write_task_results import classify

SUITE = "collab-overcooked-exam"
TASKS = ROOT / "game_first_exam/tasks"
PLAN = tomllib.loads((ROOT / "configs/game_suites" / (SUITE + ".toml")).read_text(encoding="utf-8"))
CATALOG = tomllib.loads((ROOT / "configs/native_benchmarks/collab-overcooked.toml").read_text(encoding="utf-8"))
ATTEMPTS = CATALOG["repetitions"]
QUESTIONS = {row["name"]: row["family"] for row in PLAN["tasks"]}


def read(path):
    return json.loads(path.read_bytes())


def frozen_tasks():
    schema = load_schema("collab_overcooked")
    frozen = {}
    for name, family in QUESTIONS.items():
        task = tc.task_dir(name, TASKS)
        digest = tc.digest(task)
        if digest != (task / "DIGEST").read_text().strip():
            raise ValueError(f"{name}: stale digest")
        instance = read(task / "tests/instance.json")
        schema.validate(instance)
        if instance["family"] != family:
            raise ValueError(f"{name}: wrong recipe level")
        frozen[name] = (digest, instance)
    orders = [spec["env_id"] for _, spec in frozen.values()]
    levels = CATALOG["levels"]
    if CATALOG.get("level_weights_percent") != {"level_5": 40, "level_6": 60}:
        raise ValueError("Unexpected exam level weights")
    if (len(PLAN["tasks"]) != len(orders) or orders != CATALOG["exam"]
            or orders != list(schema.ORDERS) or set(levels) != {"level_5", "level_6"}
            or any(levels[level] != [o for o in orders if schema.ORDERS[o] == level] for level in levels)
            or any(len(orders_at_level) != 5 for orders_at_level in levels.values())
            or type(ATTEMPTS) is not int or ATTEMPTS != 2):
        raise ValueError("Manifest and native schedule disagree")
    return frozen


def check_budget(config):
    for key in ("timeout_multiplier", "agent_timeout_multiplier", "verifier_timeout_multiplier",
                "agent_setup_timeout_multiplier", "environment_build_timeout_multiplier"):
        if config.get(key) not in (None, 1):
            raise ValueError(f"Nonstandard {key}")
    for service in ("agent", "verifier"):
        if any(value is not None for key, value in config.get(service, {}).items() if key.endswith("timeout_sec")):
            raise ValueError("Overridden timeout")


def check_identity(job_id, entry, result, trial):
    cfg = result["config"]
    check_budget(cfg)
    agent = entry["agent"]
    if (not result.get("id") or result["trial_name"] != trial.name or cfg["job_id"] != job_id
            or result["task_name"].split("/")[-1] != entry["task"]["name"]
            or cfg["task"]["path"] != entry["task"]["path"]
            or any(cfg["agent"].get(k) != v for k, v in agent.items())
            or cfg.get("extra_instruction_paths") or cfg.get("extra_instructions")
            or cfg.get("install_only") or cfg.get("source_trial")):
        raise ValueError("Trial identity or profile differs from its lock")
    model = ((result.get("agent_info") or {}).get("model_info") or {}).get("name")
    if agent.get("import_path") == "collab_direct:PairedDirect":
        if model is not None and not model_matches(agent, result["agent_info"]["model_info"]):
            raise ValueError("Actual model differs from its lock")
    elif model is not None and model != agent["model_name"]:
        raise ValueError("Actual model differs from its lock")
    return model


def checked_rewards(trial, instance, rewards):
    data = trial / "artifacts/data"
    evidence = trial / "artifacts/evidence"
    output = trial / "verifier"
    final = read(data / "final.json")
    # gpt-4o is the fixed upstream log directory, not the Harbor model.
    _, status, corrections = evidence_for(instance, final, evidence, data, "gpt-4o")
    native = report_scores(instance["env_id"], output, corrections)
    expected, metrics = checked_result(instance, final, status, corrections, native)
    if (read(output / "final.json") != status or read(output / "metrics.json") != metrics
            or read(output / "reward.json") != rewards
            or any(rewards.get(k) != v for k, v in expected.items())):
        raise ValueError("Verifier, sealed trajectory and Harbor result disagree")
    return expected


def read_trial(trial, result, entry, job_id, instance):
    model = check_identity(job_id, entry, result, trial)
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    status, why, over = classify(trial, result, rewards)
    if status == "not_a_result":
        return {"void": why}
    if not model or not (result.get("verifier") or {}).get("finished_at"):
        raise ValueError("Missing model or verifier completion")
    rw = checked_rewards(trial, instance, rewards)
    disqualified = over and "ended_session_end" not in rewards
    timeout = (result.get("exception_info") or {}).get("exception_type") == "AgentTimeoutError"
    return {**rw, "timed_out": bool(timeout or rw["control_timed_out"]),
            "disqualified": disqualified, "points": 0 if disqualified else rw["exam_score"]}


def summarize(rows):
    count = len(rows)

    def average(key):
        return round(mean(row[key] for row in rows), 6) if rows else None

    return {"graded": count, "mean_score_100": average("points"),
            "mean_native_score_100": average("native_exam_score"),
            "on_time_rate": average("on_time"), "late_rate": average("late"),
            "undelivered_rate": round(sum(not row["delivered"] for row in rows) / count, 6) if count else None,
            "mean_PC": average("PC"), "mean_native_PC": average("native_PC"),
            "mean_IC": average("IC"), "mean_RC": average("RC"),
            "timeouts": sum(row["timed_out"] for row in rows),
            "disqualified": sum(row["disqualified"] for row in rows),
            "oven_corrections": sum(row["oven_corrections"] for row in rows)}


def score(jobs):
    jobs = consistent_jobs(jobs)
    frozen = frozen_tasks()
    profile = None
    seen_jobs, seen_trials = set(), set()
    graded = defaultdict(list)
    voids, replacements, pending = [], [], []
    vacancies = defaultdict(deque)
    for job in jobs:
        config = read(job / "config.json")
        check_budget(config)
        config_agent, = config["agents"]
        check_budget({"agent": config_agent})
        job_id = read(job / "result.json")["id"]
        if not job_id or job_id in seen_jobs:
            raise ValueError("A job can only be used once")
        seen_jobs.add(job_id)
        locked = {}
        for entry in read(job / "lock.json")["trials"]:
            task, agent = entry["task"], entry["agent"]
            name = task["name"]
            check_budget(entry)
            if name in locked or name not in frozen or exam_digest(task) != frozen[name][0]:
                raise ValueError("Duplicate, unknown or stale task in job lock")
            if (agent.get("import_path") not in {"collab_codex:PairedCodex", "collab_direct:PairedDirect"} or not agent.get("model_name")
                    or any(config_agent.get(k) != agent.get(k) for k in ("import_path", "model_name"))
                    or config_agent.get("kwargs", {}) != agent.get("kwargs", {})
                    or any(config_agent.get(k, v) != v for k, v in agent.items())):
                raise ValueError("Expected the locked paired profile")
            if profile is None:
                profile = agent
            if profile != agent:
                raise ValueError("Different models or settings across jobs")
            locked[name] = entry
        for path in sorted(job.glob("*/result.json")):
            entry = read(path.with_name("lock.json"))
            name = entry["task"]["name"]
            if locked.pop(name, None) != entry:
                raise ValueError("Trial and job locks disagree")
            result = read(path)
            trial_id = result["id"]
            if trial_id in seen_trials:
                raise ValueError("Duplicate trial")
            seen_trials.add(trial_id)
            record = {"task": name, "job_id": job_id, "trial_id": trial_id}
            try:
                row = read_trial(path.parent, result, entry, job_id, frozen[name][1])
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                raise ValueError(f"{path.parent}: incomplete or conflicting evidence ({exc})") from exc
            if "void" in row:
                voids.append({**record, "reason": row["void"]})
                vacancies[name].append(trial_id)
                continue
            if len(graded[name]) >= ATTEMPTS:
                raise ValueError(f"{name}: more valid attempts than the frozen schedule")
            graded[name].append(row)
            if len(graded[name]) + len(vacancies[name]) > ATTEMPTS:
                replacements.append({**record, "replaces": vacancies[name].popleft()})
        pending.extend({"job_id": job_id, "task": name} for name in locked)

    missing = {k: ATTEMPTS - len(graded[k]) for k in QUESTIONS if len(graded[k]) < ATTEMPTS}
    complete = not missing and not pending
    weights = CATALOG["level_weights_percent"]
    by_level = {}
    # Use unrounded recipe means. An unfinished level cannot contribute a partial score.
    unfinished = set(missing) | {row["task"] for row in pending}
    for level, weight in weights.items():
        names = [k for k, family in QUESTIONS.items() if family == level]
        level_mean = None
        if unfinished.isdisjoint(names):
            level_mean = mean(mean(row["points"] for row in graded[k]) for k in names)
        by_level[level] = {"weight_percent": weight, "mean_score_100": level_mean}
    total = None
    if complete:
        total = sum(row["weight_percent"] * row["mean_score_100"] for row in by_level.values()) / 100
    by_task = {k: {"level": level, "weight_percent": weights[level] / len(CATALOG["levels"][level]),
                   **summarize(graded[k]),
                   "invalid": sum(v["task"] == k for v in voids)} for k, level in QUESTIONS.items()}
    return {"suite": SUITE, "version": PLAN["version"], "complete": complete,
            "score_100": round(total, 1) if complete else None,
            "planned": len(QUESTIONS) * ATTEMPTS, "graded": sum(map(len, graded.values())),
            "missing": missing, "per_level": by_level, "per_task": by_task, "voids": voids,
            "replacements": replacements, "pending": pending}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    print(json.dumps(score(parser.parse_args().jobs), indent=2, allow_nan=False))
