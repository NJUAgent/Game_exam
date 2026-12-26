"""Check restricted Harbor controls, the recorded trajectory and the complete replay."""
import json
import os
import subprocess
import sys
from pathlib import Path

from game_run_status import check_report, report_complete
from rank_minimetro import grade, task_dir, validate_metrics, verify_task, write_harbor_report

TASK = "minimetro-delta-i05-standard"


def read(path):
    return json.loads(path.read_bytes())


def check_trace(data, final):
    records = [json.loads(line) for line in (data / "episode.jsonl").read_text().splitlines()]
    steps = final["steps"]
    actions = read(task_dir(TASK) / "solution/actions.json")
    rows = records[1:-1]
    if (len(records) != steps + 2 or records[0] != {"event": "start", "instance_sha256": final["instance_sha256"]}
            or records[-1] != {"event": "final", **final}
            or len({row["request_id"] for row in rows}) != steps
            or sum(row["reward"] for row in rows) != final["return"]):
        raise ValueError("recording differs from sealed evidence")
    for i, row in enumerate(rows):
        if (row["event"], row["step"], row["action"]) != (
                "step", i + 1, actions[i] if i < len(actions) else "0 0 0"):
            raise ValueError(f"unexpected reference action at step {i + 1}")
    if (read(data / "recording.json") != {"render_error": None, "video_source": "live"}
            or not (data / "replay.last.png").stat().st_size):
        raise ValueError("missing or failed live recording")
    # Decode the video, including the initial frame of a zero-decision episode.
    result = subprocess.run(
        [os.environ.get("FFMPEG", "ffmpeg"), "-v", "error", "-xerror", "-i", str(data / "replay.mp4"),
         "-progress", "pipe:1", "-f", "null", "-"], check=True, text=True, stdout=subprocess.PIPE)
    frames = [int(line[6:]) for line in result.stdout.splitlines() if line.startswith("frame=")]
    if not frames or frames[-1] != steps + 1:
        raise ValueError("video frame count differs from trajectory")


def check(job, agent, steps, deliveries, clock, reason):
    if check_report([job]):
        raise ValueError(f"incomplete {agent} job")
    report = write_harbor_report(job)
    row, = report["trials"]
    if (not report_complete(report) or not report["images_complete"] or not report["instructions_complete"]
            or report["harbor_version"] != "0.31.0" or not report["require_isolation"]
            or report["agent"] != agent or report["model"] or row["task"] != TASK or row["agent_type"] != "coding"
            or not row["valid"] or row["exception"] or row["invalid_actions"]
            or row["resource_monitor_missing"] != 0 or row["resource_enforced"] != 1
            or row["network"]["agent"] != {"network_mode": "allowlist", "allowed_hosts": ["sim"]}
            or row["network"]["verifier"] != {"network_mode": "no-network", "allowed_hosts": []}):
        raise ValueError(f"unexpected {agent} run conditions in {job}")
    task = task_dir(TASK)
    verify_task(report, row, (task / "DIGEST").read_text().strip())
    trial = job / row["trial"]
    isolation = row["network"]["isolation"]
    if (read(trial / "result.json")["verifier_environment_mode"] != "separate"
            or set(isolation) != {"agent", "verifier"}
            or isolation["agent"]["services"]["rcb_monitor"]["networks"]
            or row["harbor_instruction_sha256"] != row["instruction_sha256"]):
        raise ValueError(f"inconsistent isolation or instruction for {agent}")
    data = trial / "artifacts/data"
    final = read(data / "final.json")
    evidence = grade(final, read(task / "tests/instance.json"), validate_metrics)
    rewards = read(trial / "verifier/reward.json")
    if (evidence["reason"] != reason or final["metrics"]["simulation_time_ms"] != clock
            or evidence["steps"] != steps or evidence["primary_score"] != deliveries
            or not rewards["result_valid"]
            or any(row[key] != evidence[key] or rewards[key] != evidence[key]
                   for key in ("steps", "return", "primary_score", "success"))):
        raise ValueError(f"unexpected {agent} grade in {job}")
    check_trace(data, final)
    samples = (trial / "artifacts/var/rcb-monitor/samples.jsonl").read_text().splitlines()
    limits = read(trial / "verifier/resource_limits.json")
    expected = read(task / "environment/rcb_monitor/limits.json")
    if (limits["limits"] != expected or limits["monitor"]["n_samples"] != len(samples)
            or limits["record_problems"] or limits["over_caps"]):
        raise ValueError("inconsistent resource evidence")
    containers = [c for line in samples for c in json.loads(line)["containers"]]
    for role, service in (("main", "main"), ("sidecar", "sim")):
        observed = [c["runtime"] for c in containers if c["role"] == role]
        caps = expected["caps"][service]
        if not observed or any(c.get(k) != caps[k] for c in observed for k in ("cpus", "memory_gb", "pids")):
            raise ValueError(f"missing or unexpected {service} runtime limits")
    print(f"{agent} steps={steps} deliveries={deliveries} simulation_ms={clock} {reason} "
          f"frames={steps + 1} samples={len(samples)} enforced={row['resource_enforced']}")


if __name__ == "__main__":
    check(Path(sys.argv[1]), "oracle", 1148, 22, 114750, "native_terminated")
    check(Path(sys.argv[2]), "nop", 0, 0, 0, "agent_finished")
