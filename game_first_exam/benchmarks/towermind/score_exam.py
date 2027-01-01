"""Aggregate a complete TowerMind exam or the explicitly labeled five-level sample."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]
from exam_metrics import verify, rewards_for
from instance_schema import LEVEL_SECONDS, SEEDS
from prepare_games import load_suite
from game_agent_config import effective_agent_id
from harbor.models.trial.config import AgentConfig
from benchmark_tools.exam_binding import sample_count
from benchmark_tools.direct_binding import consistent_jobs, exam_digest, executed_as
from benchmark_tools.exam_audit import audit_complete
from write_task_results import classify

SUITE = "towermind-exam"
VERSION = "1.4.0"
ATTEMPTS = 1


def read(path):
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return value


def frozen():
    plan, tasks = load_suite(ROOT / "configs/game_suites" / (SUITE + ".toml"))
    expected = {f"towermind-level-{level}-i{i:02d}-standard": (level, seed)
                for level in LEVEL_SECONDS for i, seed in enumerate(SEEDS, 1)}
    if (plan["name"] != f"games-{SUITE}-v{VERSION}" or plan["version"] != VERSION
            or plan["tier"] != "evaluation" or set(tasks) != set(expected)):
        raise ValueError("wrong TowerMind edition or schedule")
    for name, (path, cfg, x) in tasks.items():
        level, seed = expected[name]
        if (x["benchmark"] != "towermind" or (x["level_id"], x["seed"]) != (level, seed)
                or cfg["agent"]["timeout_sec"] != LEVEL_SECONDS[level] or cfg["agent"]["network_mode"] != "public"
                or cfg["verifier"]["timeout_sec"] != 600 or cfg["verifier"]["environment_mode"] != "separate"):
            raise ValueError(f"{name}: unexpected level, seed or time limit")
    return plan, {n: (x, (p / "DIGEST").read_text().strip()) for n, (p, _, x) in tasks.items()}


def check_budget(config, seconds):
    agent = config.get("agent", {})
    env = config.get("environment") or {}
    verifier = config.get("verifier") or {}
    for key in ("timeout_multiplier", "agent_timeout_multiplier", "verifier_timeout_multiplier"):
        factor = config.get(key, 1)
        if factor is None and key != "timeout_multiplier":
            continue
        if type(factor) not in (int, float) or factor != 1:
            raise ValueError(f"modified {key}")
    for service, budget in ((agent, seconds), (verifier, 600)):
        cap = service.get("max_timeout_sec")
        if service.get("override_timeout_sec") not in (None, budget) or (cap is not None and cap < budget):
            raise ValueError("modified execution time limit")
    if (config.get("install_only") or config.get("extra_instructions") or config.get("extra_instruction_paths")
            or config.get("source_trial") or agent.get("resume_trajectory") or agent.get("load_trajectory")
            or verifier.get("disable") or env.get("extra_docker_compose")
            or any(k.startswith("override_") and v is not None for k, v in env.items())):
        raise ValueError("modified environment, instructions or session")


def trial_score(trial, result, instance):
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    output = trial / "verifier"
    data = trial / "artifacts/data"
    saved = read(output / "reward.json") if (output / "reward.json").is_file() else {}
    if saved and rewards and saved != rewards:
        raise ValueError(f"{trial.name}: Harbor and saved rewards disagree")
    report = read(output / "metrics.json") if (output / "metrics.json").is_file() else {}
    status, why, over = classify(trial, result, rewards)
    exception = (result.get("exception_info") or {}).get("exception_type")
    if status == "not_a_result":
        # Missing or conflicting evidence cannot be discarded as a free retry.
        if (report.get("error_category") == "evidence" or report.get("result_valid")
                or (not rewards and exception in (None, "AgentTimeoutError"))):
            return None, None
        return None, why
    if not audit_complete(trial):
        return None, None
    if (not saved or not rewards or not report or not (data / "final.json").is_file()
            or not (data / "episode.jsonl").is_file()):
        return None, None
    final = read(data / "final.json")
    verified = verify(final, instance, data / "episode.jsonl")
    if not verified["result_valid"] or report != verified:
        raise ValueError(f"{trial.name}: metrics disagree with the sealed final")
    if (output / "final.json").is_file() and read(output / "final.json") != final:
        raise ValueError(f"{trial.name}: conflicting finals")
    for key, value in rewards_for(verified).items():
        if rewards.get(key) != value:
            raise ValueError(f"{trial.name}: inconsistent reward {key}")
    m = verified["native_metrics"]
    points = 0 if over and "ended_session_end" not in rewards else verified["primary_score"]
    details = {k: m[k] for k in (
        "base_health", "health_at_handoff", "wave_reached", "total_waves", "game_seconds",
        "agent_steps", "settlement_steps", "control_end", "native_counted_actions", "native_invalid_actions",
        "native_return")}
    details.update(points=points, seed=instance["seed"], level=instance["level_id"],
                   harbor_timeout=exception == "AgentTimeoutError", won=final["success"])
    return details, None


def identity(agent):
    # Imported controllers may omit the display name. Bind the class path as well.
    parsed = AgentConfig.model_validate(agent)
    return (effective_agent_id(parsed), parsed.name, parsed.import_path, parsed.model_name, parsed.kwargs)


def check_execution(trial, entry, result, seconds):
    """Harbor saves a sparse input config and an expanded config in the result."""
    cfg = result["config"]
    saved = read(trial / "config.json")
    check_budget(saved, seconds)
    if (saved["trial_name"] != trial.name or saved["job_id"] != cfg["job_id"]
            or saved["task"]["path"] != cfg["task"]["path"]
            or saved["task"].get("source") != cfg["task"].get("source")
            or cfg["task"].get("source") != entry["task"].get("source")
            or identity(saved.get("agent", {"name": "oracle"})) != identity(cfg["agent"])):
        raise ValueError(f"{trial.name}: wrong saved trial configuration")
    for key in ("agent", "environment", "verifier"):
        effective = cfg.get(key) or {}
        for source in (saved, entry):
            for name, value in (source.get(key) or {}).items():
                if key == "verifier" and name == "environment_mode":
                    continue  # Harbor records the resolved mode separately.
                if effective.get(name) != value:
                    raise ValueError(f"{trial.name}: inconsistent {key}.{name}")
    mode = result.get("verifier_environment_mode")
    if mode != (entry.get("verifier") or {}).get("environment_mode") or mode != "separate":
        raise ValueError(f"{trial.name}: expected the locked isolated verifier")
    info = result["agent_info"]
    actual = info.get("model_info") or {}
    expected = cfg["agent"].get("model_name")
    if cfg["agent"].get("import_path") == "agents.direct.agent:DirectModelAgent":
        if not executed_as(cfg["agent"], info):
            raise ValueError(f"{trial.name}: executed player differs from configuration")
        return
    if (not isinstance(info.get("name"), str) or not info["name"].strip()
            or (cfg["agent"].get("name") and info["name"] != cfg["agent"]["name"])
            or (expected and actual.get("name") != expected.split("/", 1)[-1])):
        raise ValueError(f"{trial.name}: executed agent or model differs from configuration")


def score(jobs):
    jobs = consistent_jobs(jobs)
    plan, tasks = frozen()
    results = {}
    unresolved, voids = [], []
    seen_jobs, seen_ids = set(), set()
    profile = None
    for job in map(Path, jobs):
        cfg, lock = read(job / "config.json"), read(job / "lock.json")
        job_id = read(job / "result.json")["id"]
        if not job_id or job_id in seen_jobs:
            raise ValueError("duplicate or missing job ID")
        seen_jobs.add(job_id)
        attempts = sample_count(cfg)
        if type(attempts) is not int or attempts != ATTEMPTS or cfg.get("retry", {}).get("max_retries", 0):
            raise ValueError("use -k 1 with automatic retries disabled")
        agent, = cfg.get("agents", [{"name": "oracle"}])  # Harbor omits its default oracle.
        remaining = list(lock["trials"])
        configured = Counter((t["path"], t.get("source")) for t in cfg["tasks"] for _ in range(attempts))
        scheduled = Counter((e["task"]["path"], e["task"].get("source")) for e in remaining)
        if not remaining or configured != scheduled:
            raise ValueError("job settings disagree with the locked trial schedule")
        counts = Counter(e["task"]["name"] for e in remaining)
        if set(counts.values()) != {attempts}:
            raise ValueError("each scheduled task must have the declared attempt count")
        for entry in remaining:
            ref = entry["task"]
            task = ref["name"]
            if task not in tasks or exam_digest(ref) != tasks[task][1]:
                raise ValueError(f"{task}: wrong exam or changed prepared copy")
            seconds = LEVEL_SECONDS[tasks[task][0]["level_id"]]
            for settings in (cfg, {"agent": agent}, entry):
                check_budget(settings, seconds)
            current = (entry["agent"], entry.get("environment"), entry.get("verifier"))
            if profile is None:
                profile = current
            if identity(agent) != identity(entry["agent"]) or profile != current:
                raise ValueError("different agents, model settings or environments")
        for path in sorted(job.glob("*/result.json")):
            trial = path.parent
            entry = read(trial / "lock.json")
            if entry not in remaining:
                raise ValueError(f"{trial.name}: trial does not match its job lock")
            remaining.remove(entry)
            task = entry["task"]["name"]
            result = read(path)
            trial_id, config = result["id"], result["config"]
            seconds = LEVEL_SECONDS[tasks[task][0]["level_id"]]
            check_budget(config, seconds)
            if (not trial_id or trial_id in seen_ids or result["trial_name"] != trial.name
                    or result["task_name"].split("/")[-1] != task or config["job_id"] != job_id
                    or config["trial_name"] != trial.name or config["task"]["path"] != entry["task"]["path"]
                    or identity(config["agent"]) != identity(entry["agent"])):
                raise ValueError(f"{trial.name}: duplicate or mismatched trial")
            seen_ids.add(trial_id)
            value, why = trial_score(trial, result, tasks[task][0])
            if why:
                voids.append({"task": task, "trial": trial_id, "reason": why})
            elif value is None or not (trial / "config.json").is_file() or not result.get("agent_info"):
                unresolved.append({"task": task, "trial": trial_id})
            else:
                check_execution(trial, entry, result, seconds)
                if task in results:
                    raise ValueError(f"{task}: duplicate valid attempt")
                results[task] = value
        unresolved.extend({"job": job_id, "task": e["task"]["name"]} for e in remaining)

    missing = {task: 1 for task in tasks if task not in results}
    complete = not missing and not unresolved
    sample = not unresolved and set(results) == {n for n, (x, _) in tasks.items() if x["seed"] == SEEDS[0]}
    levels = {}
    for level in LEVEL_SECONDS:
        samples = [v for v in results.values() if v["level"] == level]
        levels[f"level-{level}"] = {
            "weight": 100 / len(LEVEL_SECONDS), "graded": len(samples),
            "mean": mean(v["points"] for v in samples) if len(samples) == len(SEEDS) else None,
            "wins": sum(v["won"] for v in samples),
        }
    return {"suite": SUITE, "version": plan["version"], "complete": complete,
            "score_100": round(mean(r["mean"] for r in levels.values()), 1) if complete else None,
            "sample_100": round(mean(v["points"] for v in results.values()), 1) if sample else None,
            "planned": len(tasks), "graded": len(results), "missing": missing, "voids": voids,
            "unresolved": unresolved, "levels": levels, "trials": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    try:
        print(json.dumps(score(parser.parse_args().jobs), indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
