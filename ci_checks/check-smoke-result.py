#!/usr/bin/env python3
"""Fail CI if Harbor returned but the README Room oracle did not produce valid evidence."""
import json
import sys
from pathlib import Path


def check(job: Path):
    def read(path):
        return json.loads(path.read_text())

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    trials = sorted(job.glob("*/result.json"))
    require(len(trials) == 1, "expected exactly one completed trial")
    result = read(trials[0])
    require(result.get("exception_info") is None, "Harbor trial raised an exception")
    require(result.get("agent_info", {}).get("name") == "oracle", "smoke must not call a model")
    require(result["task_name"].rsplit("/", 1)[-1] == "minihack-room-i01-standard", "unexpected task")
    trial = trials[0].parent
    rewards = read(trial / "verifier/reward.json")
    require(rewards.get("result_valid") == 1, "invalid result")
    require(rewards.get("success") == 1 and rewards.get("primary_score") == 100, "Room oracle failed")
    for field in ("infra_error", "sim_error", "environment_error"):
        require(rewards.get(field) == 0, f"{field} is not zero")
    final = read(trial / "artifacts/data/final.json")
    require(final["success"] and final["steps"] == rewards["steps"] == 4, "native oracle trajectory changed")
    require(read(trial / "artifacts/data/recording.json").get("render_error") is None, "render failed")
    video = trial / "artifacts/data/replay.mp4"
    require(video.is_file() and video.stat().st_size > 0, "replay missing")
    from game_run_status import check_report
    require(check_report([job]) == 0, "incomplete GameRecords evidence or wrong Harbor job")
    require(read(job / "runtime-images.json")["complete"] is True, "runtime image capture incomplete")
    report = read(job / "game-report/summary.json")
    require(report["instructions_complete"] is True, "instruction audit incomplete")
    row, = report["trials"]
    network = row["network"]
    require(network["agent"] == {"network_mode": "allowlist", "allowed_hosts": ["sim"]},
            "Room oracle should have only the local simulator route")
    require(network["verifier"] == {"network_mode": "no-network", "allowed_hosts": []},
            "verifier should be offline")
    require(set(network["isolation"]) == {"agent", "verifier"}, "missing Docker isolation evidence")
    from hashlib import sha256
    from harbor.models.job.config import JobConfig
    from harbor.models.task.task import Task
    config = JobConfig.model_validate_json((job / "config.json").read_text())
    task = Task(config.tasks[0].path, extra_instruction_paths=config.extra_instruction_paths,
                extra_instructions=config.extra_instructions)
    require(row["harbor_instruction_sha256"] == sha256(task.instruction.encode()).hexdigest(),
            "recorded prompt differs from Harbor instruction")
    require(not rewards.get("resource_monitor_missing"), "monitor did not see main")
    samples = trial / "artifacts/var/rcb-monitor/samples.jsonl"
    require(any(c.get("role") == "main" for line in samples.read_text().splitlines()
                for c in json.loads(line)["containers"]), "no main-container sample")
    from game_reports import output_collected
    require(output_collected(trial), "main output directory was not collected")
    print(json.dumps({"task": result["task_name"], "score": rewards["primary_score"],
                      "steps": rewards["steps"], "resource_monitor_missing": rewards.get("resource_monitor_missing"),
                      "resource_enforced": rewards.get("resource_enforced"), "evidence": "complete"}, indent=2))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
