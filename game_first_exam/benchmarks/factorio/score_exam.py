"""Aggregate matching, independently verified Factorio attempts from Harbor 0.31 jobs."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]
from instance_schema import PROFILES_BY_TASK
from prepare_games import load_suite
from benchmark_tools.exam_binding import sample_count
from benchmark_tools.direct_binding import consistent_jobs, exam_digest, executed_as, model_matches
from benchmark_tools.exam_audit import audit_complete
from game_agent_config import effective_agent_id
from harbor.models.trial.config import AgentConfig
from verify import check, rewards_for
from write_task_results import classify

SUITE = "factorio-exam"
VERSION = "6.0.0"
ATTEMPTS = 3
# No policy decision is inferred from a bare missing reward or a generic error.
START_FAILURES = {"EnvironmentStartTimeoutError", "AgentSetupTimeoutError", "SandboxBuildFailedError",
                  "AgentAuthenticationError", "DockerException", "ImageNotFound"}


def read(path):
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return value


def frozen():
    plan, tasks = load_suite(ROOT / "configs/game_suites" / (SUITE + ".toml"))
    expected = {"factorio-" + key.replace("_", "-") + "-i01-standard": key for key in PROFILES_BY_TASK}
    if (plan["version"] != VERSION or plan["name"] != f"games-{SUITE}-v{VERSION}"
            or plan["tier"] != "evaluation" or set(expected) != set(tasks)):
        raise ValueError("unexpected Factorio edition or schedule")
    for name, (path, cfg, instance) in tasks.items():
        key = expected[name]
        if (instance["env_id"] != key or cfg["metadata"]["difficulty"] != PROFILES_BY_TASK[key][0]
                or cfg["agent"]["timeout_sec"] != 3600 or cfg["agent"]["network_mode"] != "public"
                or cfg["verifier"]["timeout_sec"] != 600):
            raise ValueError(f"{name}: unexpected factory, difficulty or time budget")
    return plan, {n: (x, (p / "DIGEST").read_text().strip()) for n, (p, _, x) in tasks.items()}


def check_budget(config):
    agent = config.get("agent", {})
    env = config.get("environment") or {}
    verifier = config.get("verifier") or {}
    for key in ("timeout_multiplier", "agent_timeout_multiplier", "verifier_timeout_multiplier"):
        factor = config.get(key, 1)
        if factor is None and key != "timeout_multiplier":
            continue
        if type(factor) not in (int, float) or factor != 1:
            raise ValueError(f"modified {key}")
    for service, budget in ((agent, 3600), (verifier, 600)):
        cap = service.get("max_timeout_sec")
        if (service.get("timeout_sec") not in (None, budget)
                or service.get("override_timeout_sec") not in (None, budget)
                or (cap is not None and cap < budget)):
            raise ValueError("modified execution time limit")
    for section in (config, agent, env, verifier):
        if any(str(k).startswith("RCB_") for k in (section.get("env") or {})):
            raise ValueError("modified runtime limits")
    if (config.get("install_only") or config.get("extra_instructions") or config.get("extra_instruction_paths")
            or config.get("source_trial") or agent.get("resume_trajectory") or agent.get("load_trajectory")
            or verifier.get("disable") or verifier.get("environment_mode") not in (None, "separate")
            or verifier.get("network_mode") not in (None, "no-network")
            or env.get("extra_docker_compose") or env.get("mounts")
            or any(k.startswith("override_") and v is not None for k, v in env.items())):
        raise ValueError("modified environment, instructions or session")


def trial_score(trial, result, instance):
    """Return points and a void reason. (None, None) is unresolved and blocks the total."""
    output = trial / "verifier"
    data = trial / "artifacts/data"
    episode = trial / "artifacts/evidence/episode.json"
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    saved = read(output / "reward.json") if (output / "reward.json").is_file() else {}
    report = read(output / "metrics.json") if (output / "metrics.json").is_file() else {}
    exception = (result.get("exception_info") or {}).get("exception_type")
    if saved and rewards and saved != rewards:
        raise ValueError(f"{trial.name}: saved rewards and Harbor disagree")
    if not rewards and not saved and not report:
        if exception in START_FAILURES and not (data / "final.json").exists() and not episode.exists():
            return None, exception
        if exception in {"VerifierTimeoutError", "DownloadVerifierDirError"} and episode.is_file() and (
                data / "final.json").is_file() and (data / "episode.jsonl").is_file():
            events = [json.loads(line) for line in (data / "episode.jsonl").read_bytes().splitlines()]
            check(instance, read(data / "final.json"), read(episode), events)
            return None, exception
    if not (saved and rewards and report and episode.is_file() and (data / "final.json").is_file()
            and (data / "episode.jsonl").is_file()):
        return None, None
    final = read(data / "final.json")
    if (output / "final.json").is_file() and read(output / "final.json") != final:
        raise ValueError(f"{trial.name}: conflicting finals")
    trace = read(episode)
    events = [json.loads(line) for line in (data / "episode.jsonl").read_bytes().splitlines()]
    verified = check(instance, final, trace, events)
    if verified != report:
        raise ValueError(f"{trial.name}: inconsistent verifier metrics")
    expected = rewards_for(verified, instance["env_id"], trace["steps"])
    # Harbor normalizes numeric reward types. The saved verifier report retains types.
    # rcb_limits.py runs after the verifier. It adds resource telemetry and can
    # explicitly void a grade when the infrastructure fails.
    limits = output / "resource_limits.json"
    monitor_void = limits.is_file() and read(limits).get("verdict", "").startswith("not a result:")
    if monitor_void:
        if not saved.get("resource_service_oom"):
            if saved.get("success_before_limits") != expected["success"]:
                raise ValueError(f"{trial.name}: missing pre-monitor verdict")
            expected["success"] = 0
        expected["infra_error"] = 1
    extras = set(saved) - set(expected)
    if (set(rewards) != set(saved) or not set(expected) <= set(saved)
            or any(not k.startswith(("resource_", "limits_", "session_log_", "peak_", "over_"))
                   and not (monitor_void and k == "success_before_limits") for k in extras)
            or any(type(saved[k]) not in (bool, int, float) or not math.isfinite(saved[k]) for k in extras)):
        raise ValueError(f"{trial.name}: wrong reward fields")
    for key, value in expected.items():
        if (saved[key] != value or rewards[key] != value or type(saved[key]) is not type(value)
                or (type(rewards[key]) is bool and type(value) is not bool)):
            raise ValueError(f"{trial.name}: inconsistent reward {key}")
    if (output / "reward.txt").is_file() and float((output / "reward.txt").read_text()) != expected["success"]:
        raise ValueError(f"{trial.name}: conflicting success verdict")
    if not verified["result_valid"]:
        return None, "environment_error"
    if monitor_void:
        return None, "resource_monitor"
    if exception == "AgentAuthenticationError" and not verified["success"]:
        return None, exception
    status, reason, over = classify(trial, result, rewards)
    if status == "not_a_result":
        # A generic exception attached to a complete trace cannot erase a valid attempt.
        return None, reason if not exception or exception == "AgentTimeoutError" else None
    if not audit_complete(trial):
        return None, None
    return (0.0 if over else verified["primary_score"]), None


def identity(agent):
    # Imported controllers may omit the display name. Bind the class path as well.
    parsed = AgentConfig.model_validate(agent)
    return (effective_agent_id(parsed), parsed.name, parsed.import_path, parsed.model_name, parsed.kwargs)


def check_execution(trial, entry, result):
    """Harbor saves a sparse input config and an expanded config in the result."""
    cfg = result["config"]
    saved = read(trial / "config.json")
    check_budget(saved)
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
    exception = (result.get("exception_info") or {}).get("exception_type")
    if mode is None and exception in START_FAILURES and not result.get("verifier_result"):
        return
    if mode != (entry.get("verifier") or {}).get("environment_mode") or mode != "separate":
        raise ValueError(f"{trial.name}: expected the locked isolated verifier")
    info = result["agent_info"]
    actual = info.get("model_info") or {}
    if cfg["agent"].get("import_path") == "agents.direct.agent:DirectModelAgent":
        if not executed_as(cfg["agent"], info):
            raise ValueError(f"{trial.name}: wrong direct player or model")
    elif (not info.get("name") or (cfg["agent"].get("name") and info["name"] != cfg["agent"]["name"])
          or not model_matches(cfg["agent"], actual)):
        raise ValueError(f"{trial.name}: executed agent or model differs from configuration")


def score(jobs):
    plan, tasks = frozen()
    jobs = consistent_jobs(jobs)
    points = defaultdict(list)
    trials = {}
    unresolved, voids = [], []
    seen_jobs, seen_ids = set(), set()
    profile = None
    for job in map(Path, jobs):
        cfg, lock = read(job / "config.json"), read(job / "lock.json")
        summary = read(job / "result.json")
        job_id = summary["id"]
        if not job_id or job_id in seen_jobs:
            raise ValueError("duplicate or missing job ID")
        seen_jobs.add(job_id)
        check_budget(cfg)
        attempts = sample_count(cfg)
        if type(attempts) is not int or not 1 <= attempts <= ATTEMPTS or cfg.get("retry", {}).get("max_retries", 0):
            raise ValueError("use -k 1 through -k 3 with automatic retries disabled")
        agent, = cfg.get("agents", [{"name": "oracle"}])
        check_budget({"agent": agent})
        remaining = list(lock["trials"])
        configured = Counter((t["path"], t.get("source")) for t in cfg["tasks"] for _ in range(attempts))
        scheduled = Counter((e["task"]["path"], e["task"].get("source")) for e in remaining)
        if (not remaining or configured != scheduled or summary.get("n_total_trials", len(remaining)) != len(remaining)
                or (lock.get("retry") or {}).get("max_retries", 0)):
            raise ValueError("job settings disagree with the locked trial schedule")
        counts = Counter(e["task"]["name"] for e in remaining)
        if set(counts.values()) != {attempts}:
            raise ValueError("each scheduled task must have the declared attempt count")
        for entry in remaining:
            check_budget(entry)
            ref = entry["task"]
            task = ref["name"]
            if task not in tasks or exam_digest(ref) != tasks[task][1]:
                raise ValueError(f"{task}: wrong exam or changed prepared copy")
            if entry["agent"].get("import_path") == "agents.direct.agent:DirectModelAgent":
                options = entry["agent"].get("kwargs", {})
                if (options.get("input_mode") != "text" or options.get("max_tokens") != 4096
                        or options.get("request_timeout_sec") != 120):
                    raise ValueError("Wrong direct Factorio model budget")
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
            check_budget(config)
            if (not trial_id or trial_id in seen_ids or result["trial_name"] != trial.name
                    or result["task_name"].split("/")[-1] != task or config["job_id"] != job_id
                    or config["trial_name"] != trial.name or config["task"]["path"] != entry["task"]["path"]
                    or identity(config["agent"]) != identity(entry["agent"])):
                raise ValueError(f"{trial.name}: duplicate or mismatched trial")
            seen_ids.add(trial_id)
            if (trial / "config.json").is_file():
                if result.get("agent_info"):
                    check_execution(trial, entry, result)
                else:
                    check_budget(read(trial / "config.json"))
            value, why = trial_score(trial, result, tasks[task][0])
            if why:
                voids.append({"task": task, "trial": trial_id, "reason": why})
            elif value is None or not (trial / "config.json").is_file() or not result.get("agent_info"):
                unresolved.append({"task": task, "trial": trial_id})
            else:
                report = read(trial / "verifier/metrics.json")
                trace = read(trial / "artifacts/evidence/episode.json")
                final = read(trial / "artifacts/data/final.json")
                steps = trace["steps"]
                metadata = (result.get("agent_result") or {}).get("metadata") or {}
                direct = metadata.get("direct", {})
                trials[trial_id] = {"task": task, "steps": len(steps), "stop": final["reason"],
                                    "controller_stop": direct.get("reason"),
                                    "decisions": direct.get("model_calls"),
                                    "first_quota_s": next((s["completed_s"] for s in steps if s["terminated"]), None),
                                    "engine_s": sum(s["completed_s"] - s["accepted_s"] for s in steps),
                                    "model_ms": direct.get("latency_ms"),
                                    "points": value, "won": bool(report["success"]),
                                    "peak": report["native_metrics"]["peak_automatic_units"],
                                    "components": {k: report["native_metrics"][k] for k in
                                                   ("peak_points", "intact_points", "automatic_points")},
                                    **report["diagnostics"]}
                points[task].append(value)
                if len(points[task]) > ATTEMPTS:
                    raise ValueError(f"{task}: more than three valid attempts")
        unresolved.extend({"job": job_id, "task": e["task"]["name"]} for e in remaining)

    missing = {k: ATTEMPTS - len(points[k]) for k in tasks if len(points[k]) < ATTEMPTS}
    complete = not missing and not unresolved
    sample = not unresolved and all(len(points[n]) == 1 for n in tasks)
    levels = {}
    for level in ("easy", "medium", "hard"):
        names = [n for n, (x, _) in tasks.items() if PROFILES_BY_TASK[x["env_id"]][0] == level]
        grades = [mean(points[n]) for n in names if points[n]]
        levels[level] = {"weight": len(names) * 20, "graded": sum(len(points[n]) for n in names),
                         "mean": mean(grades) if len(grades) == len(names) else None}
    # Equal weights per question. A tier with two questions therefore contributes 40 points.
    total = mean(mean(points[n]) for n in tasks) if complete or sample else None
    agent = profile[0] if profile else {}
    mode = "direct_llm" if agent.get("import_path") == "agents.direct.agent:DirectModelAgent" else "coding"
    return {"agent_type": mode if profile else None, "model": agent.get("model_name"),
            "suite": SUITE, "version": plan["version"], "complete": complete, "planned": len(tasks) * ATTEMPTS,
            "graded": sum(map(len, points.values())), "missing": missing, "voids": voids, "unresolved": unresolved,
            "scores": dict(points), "levels": levels, "trials": trials,
            "sample_100": round(total, 1) if sample else None, "score_100": round(total, 1) if complete else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    try:
        print(json.dumps(score(parser.parse_args().jobs), indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
