"""Aggregate three complete independent rounds of ReconChess without model calls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from benchmark_tools.exam_binding import consistent_jobs, exam_digest, sample_count
from benchmark_tools.exam_audit import audit_complete


def read(path):
    return json.loads(path.read_bytes())


def score(jobs):
    plan = tomllib.loads((ROOT / "configs/game_suites/reconchess-exam.toml").read_text())
    expected = {row["name"]: row["family"] for row in plan["tasks"]}
    if Counter(expected.values()) != {"seek": 6, "belief": 6, "shield": 6} or len(jobs) != 3:
        raise ValueError("Expected three complete rounds and six tasks in each of three groups")
    wins, ids, trials = Counter(), set(), set()
    profile = None
    for job in consistent_jobs(jobs):
        config = read(job / "config.json")
        identity = read(job / "result.json")["id"]
        if (not identity or identity in ids or sample_count(config) != 1 or
                (config.get("retry") or {}).get("max_retries", 0) or config.get("timeout_multiplier", 1) != 1):
            raise ValueError("Duplicate job or modified budget")
        ids.add(identity)
        report = read(job / "game-report/summary.json")
        group = report["benchmarks"]["reconchess"]
        if (not report["complete"] or group["valid"] != 18 or set(report["tasks"]) != set(expected)):
            raise ValueError("Incomplete or wrong round")
        locked = {}
        for entry in read(job / "lock.json")["trials"]:
            ref = entry["task"]
            name = ref["name"]
            if name not in expected or name in locked:
                raise ValueError("Duplicate or unexpected task")
            digest = exam_digest(ref)
            row = report["tasks"][name]
            if (row["digest"] != ref["digest"] or row.get("instruction", {}).get("exam_digest", digest) != digest):
                raise ValueError("Report does not match the locked task")
            current = entry["agent"], entry.get("environment"), entry.get("verifier")
            if profile is None:
                profile = current
            if current != profile:
                raise ValueError("Inconsistent agent or trial settings")
            locked[name] = entry
        if set(locked) != set(expected):
            raise ValueError("Missing trial in lock")
        total = 0
        for file in job.glob("*/result.json"):
            entry = read(file.parent / "lock.json")
            name = entry["task"]["name"]
            result = read(file)
            trial_id = result["id"]
            if (not trial_id or trial_id in trials or locked.pop(name, None) != entry
                    or result["task_name"].split("/")[-1] != name):
                raise ValueError("Duplicate or mismatched trial")
            trials.add(trial_id)
            rewards = result["verifier_result"]["rewards"]
            if (rewards.get("result_valid") != 1 or rewards.get("infra_error")
                    or rewards.get("grader_error") or result.get("reward_valid") is False):
                raise ValueError("An invalid trial cannot complete a round")
            if not audit_complete(file.parent):
                raise ValueError(f"{file.parent.name}: incomplete trial evidence")
            won = rewards["success"]
            if won not in (0, 1) or read(file.parent / "verifier/reward.json")["success"] != won:
                raise ValueError("Inconsistent verifier evidence")
            wins[expected[name]] += int(won)
            total += int(won)
        if locked or total != group["successes"]:
            raise ValueError("Incomplete or inconsistent round results")
    return {"version": plan["version"], "wins": sum(wins.values()), "games": 54,
            "score_100": round(100 * sum(wins.values()) / 54, 1), "wins_by_family": dict(wins)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, nargs=3)
    print(json.dumps(score(parser.parse_args().jobs), indent=2))
