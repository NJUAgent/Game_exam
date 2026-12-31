"""Score the frozen Opus Magnum exam from independent Harbor jobs."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime")]
from grade import grade
from metric_rules import validate_metrics
from prepare_games import load_suite
from benchmark_tools.exam_binding import consistent_jobs, exam_digest
from benchmark_tools.exam_audit import audit_complete
from write_task_results import classify

SUITE = "opus-magnum-exam"
ATTEMPTS = 3
WEIGHTS = {"construction": 25, "multi-output": 75}
# Diagnostic levels are deliberately independent of the two scoring families.
LEVELS = {"O1": ("Elbow",), "O2": ("Conversion",), "O3": ("Triage", "Weave")}


def frozen_tasks():
    plan, tasks = load_suite(ROOT / "configs/game_suites" / f"{SUITE}.toml")
    instances = {name: instance for name, (_, _, instance) in tasks.items()}
    if (Counter(x["family"] for x in instances.values()) != {"construction": 1, "multi-output": 3}
            or Counter(x["env_id"] for x in instances.values()) != Counter(p for group in LEVELS.values() for p in group)
            or any(x["benchmark"] != "opus_magnum" for x in instances.values())):
        raise ValueError("Unexpected Opus Magnum exam schedule")
    # Preflight has already recomputed the package digests and compared both instances.
    digests = {name: (path / "DIGEST").read_text().strip() for name, (path, _, _) in tasks.items()}
    return plan["version"], instances, digests


def read_record(path):
    """A missing record blocks scoring. Malformed records must be reported."""
    if not path.is_file():
        return {}
    record = json.loads(path.read_bytes())
    if not isinstance(record, dict):
        raise ValueError(f"Invalid record: {path}")
    return record


TASKS = ROOT / "game_first_exam/tasks/opus-magnum"
PUZZLE_TASKS = {item["name"] for item in tomllib.loads(
    (ROOT / "configs/game_suites" / f"{SUITE}.toml").read_text(encoding="utf-8")
)["tasks"]}


def last_codex_error(lines):
    """Only the last root event can attest to a terminal Codex failure."""
    last = None
    for line in lines:
        if line.startswith("{"):
            try:
                last = json.loads(line)
            except ValueError:
                continue
    if isinstance(last, dict) and last.get("type") in ("turn.failed", "error"):
        error = last.get("error")
        message = error.get("message") if isinstance(error, dict) else last.get("message")
        return last["type"], str(message or "")
    return None, ""


def output_limit_reached(trial, r):
    """A frozen task may grade the last sealed state after a single-response cutoff."""
    ex = r.get("exception_info") or {}
    if (ex.get("exception_type") != "NonZeroAgentExitCodeError"
            or ((r.get("config") or {}).get("agent") or {}).get("name") != "codex"):
        return False
    expected = ("turn.failed", "Incomplete response returned, reason: max_output_tokens")
    if last_codex_error((ex.get("exception_message") or "").splitlines()) != expected:
        return False
    # Read policy from this checkout, never from an agent-controlled artifact.
    entry = read_record(trial / "lock.json").get("task") or {}
    name = entry.get("name")
    if name not in PUZZLE_TASKS or name != (r.get("task_name") or "").rsplit("/", 1)[-1]:
        return False
    task = TASKS / name
    if tomllib.loads((task / "task.toml").read_text(encoding="utf-8"))["metadata"].get("output_limit_policy") != "grade_final":
        return False
    try:
        if (task / "DIGEST").read_text().strip() != exam_digest(entry, task):
            return False
        with (trial / "agent/codex.txt").open(encoding="utf-8", errors="replace") as stream:
            return last_codex_error(stream) == expected
    except OSError:
        return False


def trial_result(trial, result, instance):
    """Return a credited win/loss, an explicit infrastructure void, or a missing-evidence flag."""
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    saved = read_record(trial / "verifier/reward.json")
    if saved and rewards and saved != rewards:
        raise ValueError(f"{trial.name}: Harbor and verifier rewards disagree")
    # Only the local exam recognizes this verified cutoff. Keep the original result intact.
    outcome = result
    if rewards.get("result_valid") and output_limit_reached(trial, result):
        outcome = {**result, "exception_info": None}
    status, reason, over_budget = classify(trial, outcome, rewards)
    if status == "not_a_result":
        failure = (result.get("exception_info") or {}).get("exception_type")
        # Missing files alone must not make it possible to replace a scored loss.
        if not rewards and (not failure or failure == "AgentTimeoutError" or output_limit_reached(trial, result)):
            return None, None
        return None, reason
    if not audit_complete(trial):
        return None, None
    final = read_record(trial / "artifacts/data/final.json")
    report = read_record(trial / "verifier/metrics.json")
    if not final or not report or not saved or not rewards:
        return None, None
    verified = grade(final, instance, validate_metrics)
    if not verified["result_valid"] or report != verified:
        raise ValueError(f"{trial.name}: verifier metrics disagree with the sealed final state")
    episode = trial / "artifacts/data/episode.jsonl"
    if episode.is_file():
        lines = episode.read_bytes().splitlines()
        if not lines or json.loads(lines[-1]) != {"event": "final", **final}:
            raise ValueError(f"{trial.name}: episode and final state disagree")
    for key in ("success", "primary_score", "steps", "return", "result_valid", "infra_error"):
        if rewards.get(key) != verified[key]:
            raise ValueError(f"{trial.name}: inconsistent reward field {key}")
    if over_budget and "ended_session_end" not in rewards:
        return 0, None
    return verified["native_metrics"]["solved"], None


def summarize(values):
    wins, count = sum(values), len(values)
    return {"wins": wins, "graded": count, "success_rate": wins / count if count else None}


def score(jobs):
    jobs = consistent_jobs(jobs)
    version, instances, digests = frozen_tasks()
    jobs = [Path(job).resolve() for job in jobs]
    if len(set(jobs)) != len(jobs):
        raise ValueError("A job can only be used once")
    agent = None
    trial_ids = set()
    points = defaultdict(list)
    voids, unresolved, output_limits = [], [], []
    for job in jobs:
        job_id = read_record(job / "result.json").get("id")
        locked = {}
        for entry in read_record(job / "lock.json")["trials"]:
            task = entry["task"]["name"]
            if task not in digests or exam_digest(entry["task"]) != digests[task]:
                raise ValueError(f"{task}: trial from another edition or task package")
            if entry.get("timeout_multiplier", 1) != 1:
                raise ValueError(f"{task}: modified time budget")
            if agent is None:
                agent = entry["agent"]
            if not agent or entry["agent"] != agent or task in locked:
                raise ValueError("Expected the same agent and one trial per task in each job")
            locked[task] = entry

        for path in sorted(job.glob("*/result.json")):
            trial = path.parent
            entry = read_record(trial / "lock.json")
            task = entry["task"]["name"]
            if locked.pop(task, None) != entry:
                raise ValueError(f"{trial.name}: trial does not match the job lock")
            result = read_record(path)
            config = result["config"]
            recorded = config["agent"]
            if any(recorded.get(k) != agent.get(k) for k in ("name", "model_name", "kwargs")):
                raise ValueError(f"{task}: agent or model differs from the job lock")
            if (config.get("task", {}).get("path") != entry["task"].get("path")
                    or (job_id and config.get("job_id") != job_id)):
                raise ValueError(f"{task}: result does not belong to the locked task and job")
            if (config.get("timeout_multiplier", 1) != 1 or config.get("agent_timeout_multiplier") not in (None, 1)
                    or recorded.get("override_timeout_sec") not in (None, 1800)
                    or (recorded.get("max_timeout_sec") is not None and recorded["max_timeout_sec"] < 1800)):
                raise ValueError(f"{task}: modified time budget")
            trial_id = result.get("id")
            if (not trial_id or trial_id in trial_ids or result["task_name"].split("/")[-1] != task
                    or result.get("trial_name", trial.name) != trial.name):
                raise ValueError(f"{trial.name}: duplicate or mismatched trial")
            trial_ids.add(trial_id)
            value, reason = trial_result(trial, result, instances[task])
            if reason:
                voids.append({"task": task, "trial": trial_id, "reason": reason})
            elif value is None:
                unresolved.append({"task": task, "trial": trial_id})
            else:
                points[task].append(value)
                if output_limit_reached(trial, result):
                    output_limits.append({"task": task, "trial": trial_id, "solved": value})
                if len(points[task]) > ATTEMPTS:
                    raise ValueError(f"{task}: more than three graded attempts")
        # An absent result is not evidence that the original attempt was void.
        unresolved.extend({"task": name, "job": job.name} for name in locked)

    missing = {k: ATTEMPTS - len(points[k]) for k in instances if len(points[k]) < ATTEMPTS}
    complete = not missing and not unresolved
    by_puzzle = {x["env_id"]: points[k] for k, x in instances.items()}
    levels = {level: summarize([v for p in puzzles for v in by_puzzle[p]]) for level, puzzles in LEVELS.items()}
    families = {group: summarize([v for k, x in instances.items() if x["family"] == group for v in points[k]])
                for group in WEIGHTS}
    total = sum(w * families[g]["success_rate"] for g, w in WEIGHTS.items()) if complete else None
    return {"suite": SUITE, "version": version, "complete": complete,
            "score_100": round(total, 1) if complete else None,
            "planned": len(instances) * ATTEMPTS, "graded": sum(map(len, points.values())),
            "missing": missing, "voids": voids, "unresolved": unresolved,
            "output_limits": output_limits,
            "puzzles": {p: summarize(values) for p, values in by_puzzle.items()},
            "levels": levels, "families": families}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs="+")
    try:
        print(json.dumps(score(parser.parse_args().jobs), indent=2))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
