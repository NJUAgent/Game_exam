"""Read-only exam report over retained Harbor jobs, in original-to-replacement order."""
import argparse
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
from statistics import mean
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(ROOT)]
import task_conventions as tc
from benchmark_tools.exam_binding import sample_count
from benchmark_tools.direct_binding import consistent_jobs, exam_digest, model_matches
from game_schemas import load_schema
from grade import grade
from game_first_exam.benchmarks.openttd_bench.metric_rules import checked_snapshot, check_seal
from write_task_results import classify

SUITE = "openttd-exam"
PLAN = tomllib.loads((ROOT / "configs/game_suites/openttd-exam.toml").read_text(encoding="utf-8"))
QUESTIONS = {row["name"]: row["family"] for row in PLAN["tasks"]}
WEIGHTS = {"O1": 10, "O2": 45, "O3": 45}
ATTEMPTS = 1


def read(path):
    return json.loads(path.read_bytes())


def frozen_tasks():
    schema = load_schema("openttd_bench")
    tasks = {}
    if (len(QUESTIONS) != len(PLAN["tasks"]) or Counter(QUESTIONS.values()) != {"O1": 3, "O2": 5, "O3": 5}
            or set(QUESTIONS.values()) != set(WEIGHTS) or sum(WEIGHTS.values()) != 100):
        raise ValueError("Frozen railway schedule and weights disagree")
    for name, family in QUESTIONS.items():
        task = tc.task_dir(name, ROOT / "game_first_exam/tasks")
        instance = read(task / "tests/instance.json")
        schema.validate(instance)
        digest = tc.digest(task)
        expected = f"openttd-bench-{family.lower()}-i{instance['native']['slot']:02d}-standard"
        if (digest != (task / "DIGEST").read_text().strip() or name != expected
                or instance["family"] != family):
            raise ValueError(f"{name}: stale or mismatched task")
        tasks[name] = digest, instance
    return tasks


def check_budget(config):
    for key in ("timeout_multiplier", "agent_timeout_multiplier", "verifier_timeout_multiplier",
                "agent_setup_timeout_multiplier", "environment_build_timeout_multiplier"):
        if config.get(key) not in (None, 1):
            raise ValueError(f"Nonstandard {key}")
    for service in ("agent", "verifier"):
        if any(v is not None for k, v in (config.get(service) or {}).items() if k.endswith("timeout_sec")):
            raise ValueError("Overridden timeout")


def check_identity(trial, result, entry, job_id):
    cfg = result["config"]
    check_budget(cfg)
    agent = entry["agent"]
    actual = ((result.get("agent_info") or {}).get("model_info") or {}).get("name")
    if (not result["id"] or result["trial_name"] != trial.name or cfg["job_id"] != job_id
            or result["task_name"].split("/")[-1] != entry["task"]["name"]
            or cfg["task"]["path"] != entry["task"]["path"]
            or any(cfg["agent"].get(k) != v for k, v in agent.items())
            or cfg.get("extra_instruction_paths") or cfg.get("extra_instructions")
            or cfg.get("install_only") or cfg.get("source_trial")
            or (actual is not None and not (
                model_matches(agent, result["agent_info"]["model_info"])
                if agent.get("import_path") == "agents.direct.agent:DirectModelAgent"
                else actual == agent.get("model_name")))):
        raise ValueError("Trial identity or profile differs from lock")
    return actual


def phase_seconds(result, key):
    phase = result.get(key) or {}
    if not phase.get("started_at") or not phase.get("finished_at"):
        return None
    seconds = (datetime.fromisoformat(phase["finished_at"]) - datetime.fromisoformat(phase["started_at"])).total_seconds()
    if seconds < 0:
        raise ValueError(f"Invalid {key} timing")
    return round(seconds, 3)


def timings(result, final):
    return {"agent_setup_seconds": phase_seconds(result, "agent_setup"),
            "control_seconds": phase_seconds(result, "agent_execution"),
            "settlement_seconds": final.get("elapsed_seconds"),
            "verifier_seconds": phase_seconds(result, "verifier")}


def breakdown(instance, evidence, metrics):
    """Cross-check the two native objectives against the retained accounting snapshot."""
    passenger = instance["family"] == "O1"
    year = 1952 if passenger else 1960
    companies = checked_snapshot(instance["native"], evidence, year)["companies"]
    mine = companies["0"]
    profit = (mine.get("operating_profit") or 0) if passenger else mine["operating_profit"]
    fields = {"company": 0, "operating_profit": profit, "final_year": year, "horizon_reached": 1}
    parts = {"operating_profit": profit}
    if passenger:
        count = mine.get("cargo_delivered", {}).get("PASS", 0)
        expected = 100 * min(1, max(0, count / 3000))
        fields["value/ratio_to_target:cargo_delivered_pass"] = count
        parts.update(passengers=count, passenger_points=expected)
    else:
        beaten = sum(profit > row["operating_profit"] for seat, row in companies.items() if seat != "0")
        fields["value/rank:place"] = 4 - beaten
        fields["value/ratio_to_target:operating_profit"] = profit
        income = 60 * min(1, max(0, profit / 3_000_000))
        rank = 40 * beaten / 3
        expected = income + rank
        parts.update(rank=4 - beaten, rivals_beaten=beaten, profit_points=income, rank_points=rank)
    score = metrics["exam_score"]
    if (type(score) not in (float, int) or not 0 <= score <= 100
            or not math.isclose(score, expected, rel_tol=0, abs_tol=1e-9)
            or metrics["success"] != int(expected == 100)
            or any(metrics.get(k) != v for k, v in fields.items())):
        raise ValueError("Native accounts and recorded points disagree")
    return parts


def checked_result(trial, instance, rewards):
    output = trial / "verifier"
    evidence = trial / "artifacts/evidence"
    final = read(trial / "artifacts/data/final.json")
    metrics = read(output / "metrics.json")
    native = metrics["native_metrics"]
    if read(evidence / "towns.json")["sha256"] != instance["initial_state_sha256"]:
        raise ValueError("Opening map mismatch")
    parts = breakdown(instance, read(evidence / "final.json"), native)
    verified = grade(final, instance, lambda f, _: check_seal(f, native))
    expected = {**native, "result_valid": 1, "infra_error": 0, "steps": 1, "primary_score": native["exam_score"]}
    if (verified != metrics or not verified["result_valid"]
            or any(rewards.get(k) != v for k, v in expected.items())):
        raise ValueError("Verifier and Harbor rewards disagree")
    return final, parts


def trial_row(trial, result, entry, job_id, instance):
    actual = check_identity(trial, result, entry, job_id)
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    reward_path = trial / "verifier/reward.json"
    if reward_path.exists() and read(reward_path) != rewards:
        raise ValueError("Verifier and Harbor rewards disagree")
    status, why, over = classify(trial, result, rewards)
    if status == "not_a_result" or rewards.get("result_valid") == 0:
        return {"void": why or "invalid simulation"}
    if not reward_path.exists() or not actual or not (result.get("verifier") or {}).get("finished_at"):
        raise ValueError("Missing model or verifier evidence")
    final, parts = checked_result(trial, instance, rewards)
    timing = timings(result, final)
    if timing["control_seconds"] is None:
        raise ValueError("Missing Harbor execution interval")
    disqualified = over and "ended_session_end" not in rewards
    return {**parts, **timing, "native_score_100": rewards["exam_score"],
            "score_100": 0 if disqualified else rewards["exam_score"],
            "success": bool(rewards["success"] and not disqualified), "disqualified": disqualified,
            "timed_out": (result.get("exception_info") or {}).get("exception_type") == "AgentTimeoutError"}


def score(jobs):
    jobs = consistent_jobs(jobs)
    frozen = frozen_tasks()
    profile = None
    seen_jobs, seen_trials = set(), set()
    graded, unresolved = {}, {}
    voids, replacements, pending = [], [], []
    for job in jobs:
        config = read(job / "config.json")
        check_budget(config)
        configured, = config["agents"]
        check_budget({"agent": configured})
        job_id = read(job / "result.json")["id"]
        if sample_count(config) != ATTEMPTS or (config.get("retry") or {}).get("max_retries", 0) != 0:
            raise ValueError("Use one attempt per task without automatic retries")
        if not job_id or job_id in seen_jobs:
            raise ValueError("A job can only be used once")
        seen_jobs.add(job_id)
        locked = {}
        for entry in read(job / "lock.json")["trials"]:
            task, agent = entry["task"], entry["agent"]
            name = task["name"]
            check_budget(entry)
            if (name in locked or name not in frozen or task.get("type") != "local"
                    or exam_digest(task) != frozen[name][0]):
                raise ValueError(f"{name}: duplicate, unknown or stale task")
            if (not agent.get("model_name") or any(configured.get(k) != agent.get(k)
                    for k in ("name", "model_name", "import_path"))
                    or configured.get("kwargs", {}) != agent.get("kwargs", {})):
                raise ValueError("Profile differs from job configuration")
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
                row = trial_row(path.parent, result, entry, job_id, frozen[name][1])
            except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f"{path.parent}: incomplete or conflicting evidence ({exc})") from exc
            if name in graded:
                raise ValueError(f"{name}: multiple attempts after a valid result")
            if "void" in row:
                voids.append({**record, "reason": row["void"]})
                unresolved.setdefault(name, []).append(trial_id)
                continue
            if name in unresolved:
                replacements.append({**record, "replaces": unresolved.pop(name)})
            graded[name] = {**record, **row}
        pending.extend({"task": name, "job_id": job_id} for name in locked)

    groups, questions = {}, {}
    total = 0.0
    for group, weight in WEIGHTS.items():
        names = [name for name, family in QUESTIONS.items() if family == group]
        rows = [graded[name] for name in names if name in graded]
        average = mean(row["score_100"] for row in rows) if rows else None
        successes = sum(row["success"] for row in rows)
        groups[group] = {"weight_percent": weight, "planned": len(names), "graded": len(rows),
                         "mean_score_100": average, "successes": successes,
                         "success_rate": successes / len(rows) if rows else None}
        if len(rows) == len(names):
            total += weight * average / 100
        for name in names:
            questions[name] = {"family": group, "seed": frozen[name][1]["seed"],
                               "result": graded.get(name)}
    missing = {name: 1 for name in QUESTIONS if name not in graded}
    complete = not missing and not pending
    return {"suite": SUITE, "version": PLAN["version"], "complete": complete,
            "score_100": round(total, 1) if complete else None,
            "planned": len(QUESTIONS), "graded": len(graded), "missing": missing,
            "voids": voids, "replacements": replacements, "pending": pending,
            "families": groups, "questions": questions}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    print(json.dumps(score(parser.parse_args().jobs), indent=2, allow_nan=False))
