"""Check the same frozen trajectory in the offline verifier and the host report."""
import json
from pathlib import Path
from types import SimpleNamespace

from grade import grade as standard_grade
from metric_rules import assessment, diagnostics, grade, trace_hash, validate, validate_metrics


def check_events(events, final, steps):
    """Bind every private source and native result to the independent game-standard log."""
    expected = [{"event": "start", "instance_sha256": final["instance_sha256"]}]
    for i, step in enumerate(steps, 1):
        expected.append({"event": "step", "step": i, "action": step["code_sha256"],
                         "request_id": f"fle-{i}", "reward": step["reward"],
                         "state_sha256": trace_hash([final["initial_state_sha256"], steps[:i]])})
    if final["reason"] == "environment_error":
        if len(events) < 2 or not isinstance(events[-2].get("message"), str):
            raise ValueError("Missing environment error event")
        expected.append({"event": "environment_error", "step": final["steps"],
                         **final["error"], "message": events[-2]["message"]})
    expected.append({"event": "final", **final})
    if trace_hash(events) != trace_hash(expected):
        raise ValueError("Inconsistent standard event log")


def check(instance, final, episode, events):
    result = standard_grade(final, instance, validate_metrics)
    task = SimpleNamespace(task_key=instance["env_id"], trajectory_length=instance["max_steps"])
    steps = validate(episode, task, instance["initial_state_sha256"], failed=bool(result["infra_error"]))
    if result["infra_error"]:
        # An execution error may consume an uncommitted action, a final test never does.
        phase = final["error"].get("phase")
        if (final["initial_state_sha256"] != instance["initial_state_sha256"]
                or phase not in {"step", "metrics"} or final["steps"] != len(steps) + int(phase == "step")
                or final["terminated"] or final["truncated"]
                or final["return"] != sum(s["reward"] for s in steps)):
            raise ValueError("Unconfirmed environment fault")
        check_events(events, final, steps)
        return result
    control = episode["control_elapsed_s"]
    if (type(control) not in (int, float) or not 0 <= control <= min(3600, final["elapsed_seconds"])
            or (final["reason"] == "time_limit" and control != 3600)
            or (final["reason"] == "agent_finished" and control >= 3600)):
        raise ValueError("Invalid final control clock")
    previous = 0
    for step in steps:
        start, end = step["accepted_s"], step["completed_s"]
        if (any(type(v) not in (int, float) for v in (start, end))
                or not previous <= start <= control or start >= 3600 or not start <= end <= final["elapsed_seconds"]):
            raise ValueError("Late or unordered FLE submission")
        previous = end
    if previous > control and control < 3600:
        raise ValueError("FLE execution outlasted an early hand-in")
    if (result["steps"] != len(steps) or final["truncated"] or final["invalid_actions"]
            or result["native_metrics"] != assessment(steps, episode.get("factory_test"), task.task_key)
            or result["return"] != sum(st["reward"] for st in steps)
            or final["terminated"]):
        raise ValueError("FLE evidence and live result disagree")
    check_events(events, final, steps)
    result["diagnostics"] = diagnostics(steps, task.task_key)
    result["diagnostics"]["factory_test"] = episode["factory_test"]
    result["diagnostics"]["control_elapsed_s"] = control
    return result


def rewards_for(result, task_key, steps):
    values = {k: v for k, v in result.items() if isinstance(v, (int, float))}
    if result["result_valid"]:
        # The pinned Inspect scorer uses the final production score, not throughput.
        production = steps[-1]["production_score"] if steps else 0.0
        values.update({k: v for k, v in result["native_metrics"].items() if k != "trace_sha256"})
        values["fle_inspect_score"] = min(1.0, production / 16)
        values[task_key.removesuffix("_throughput") + "_goal_reached"] = int(result["success"])
    return values


def verify(instance, final, episode, events, out):
    result = check(instance, final, episode, events)
    rewards = rewards_for(result, instance["env_id"], episode["steps"])
    if result["result_valid"]:
        native = grade(episode, out, instance["env_id"], instance["initial_state_sha256"])
        if any(rewards[k] != v for k, v in native.items()):
            raise ValueError("Native FLE Inspect scorer disagrees with trajectory")
    (out / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    (out / "reward.json").write_text(json.dumps(rewards, allow_nan=False) + "\n")
    (out / "reward.txt").write_text(str(result["success"]) + "\n")


if __name__ == "__main__":
    verify(json.loads(Path("/tests/instance.json").read_bytes()),
           json.loads(Path("/data/final.json").read_bytes()),
           json.loads(Path("/evidence/episode.json").read_bytes()),
           [json.loads(line) for line in Path("/data/episode.jsonl").read_bytes().splitlines()],
           Path("/logs/verifier"))
