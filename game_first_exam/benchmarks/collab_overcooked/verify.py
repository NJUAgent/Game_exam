"""Check sealed kitchen data before publishing any verifier reward."""
import hashlib
import json
import os
from pathlib import Path

from grade import grade
from metric_rules import exam_rewards, validate_metrics
from native_grade import episode_status, grade as native_grade


def evidence_for(instance, final, evidence, data, model):
    if "exam_score" in final["metrics"]:
        raise ValueError("The live simulator cannot set exam points")
    validate_metrics(final, instance)
    cfg = instance["native"]
    order = cfg["order"]
    log, = (evidence / "raw").rglob("experiment_*.json")
    if log.parent != evidence / "raw" / model / order:
        raise ValueError("Wrong kitchen log directory")
    payload = log.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    if (data / "native.sha256").read_text().strip() != digest:
        raise ValueError("Changed kitchen log")
    marker = evidence / "cutoff"
    cutoff = marker.read_text().strip() if marker.is_file() else None
    status = episode_status(log, order, cutoff)
    raw = json.loads(payload)
    delivered = int(bool(raw["total_order_finished"]))
    steps = status["steps"]
    if (steps != final["steps"] or raw["total_score"] != final["return"]
            or delivered != final["metrics"]["delivered"]
            or any(row["timestamp"] != t or row["order_list"] != [order]
                   or len(row["actions"]) != 2 for t, row in enumerate(raw["content"]))):
        raise ValueError("Native and live joint actions disagree")
    actions = raw["total_action_list"]
    if (not isinstance(actions, list) or len(actions) != 2 or any(not isinstance(seat, list) for seat in actions)
            or any(type(a["timestamp"]) is not int or not 0 <= a["timestamp"] < steps
                   or not isinstance(a["action"], str) for seat in actions for a in seat)):
        raise ValueError("Invalid native action history")
    on_time = int(delivered and steps <= cfg["delivery_step"])
    status.update(delivered=delivered, on_time=on_time, native_sha256=digest)
    # A completed action at joint step t is recorded at timestamp t on the
    # next observation. It may be absent on cutoff or outside the PC window.
    keep = steps if on_time else cfg["delivery_step"] - 1
    plates = set(final["metrics"]["oven_plate_steps"])
    corrections = [a["timestamp"] for a in actions[0] if a["timestamp"] in plates
                   and a["timestamp"] < keep and a["action"] == "put_obj_in_utensil(oven0)"]
    return log, status, corrections


def checked_result(instance, final, status, corrections, native):
    rewards = exam_rewards(status, native, corrections)
    # The simulator knows delivery only. Supply the independently computed
    # primary metric to the shared grader without mutating the live verdict.
    scored = {**final, "metrics": {**final["metrics"], "exam_score": rewards["exam_score"]}}
    result = grade(scored, instance, validate_metrics)
    if result["infra_error"]:
        raise ValueError("Invalid kitchen result")
    result.update(success=rewards["success"], native_sha256=status["native_sha256"],
                  oven_corrections=corrections)
    result["native_metrics"].update(rewards)
    # Keep the simulator return distinct from the independently calculated exam score.
    rewards.update({"return": result["return"], "primary_score": result["primary_score"]})
    return rewards, result


def verify(instance, final, evidence, data, output):
    log, status, corrections = evidence_for(instance, final, evidence, data, os.environ["MODEL"])
    native = native_grade(instance["env_id"], log, corrections, output)
    rewards, result = checked_result(instance, final, status, corrections, native)
    (output / "final.json").write_text(json.dumps(status, allow_nan=False) + "\n")
    (output / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    (output / "reward.txt").write_text(str(rewards["success"]) + "\n")
    (output / "reward.json").write_text(json.dumps(rewards, allow_nan=False) + "\n")


def main(tests, evidence, data, output):
    try:
        verify(json.loads((tests / "instance.json").read_bytes()),
               json.loads((data / "final.json").read_bytes()), evidence, data, output)
    except Exception as error:
        # Keep a failed evidence check distinct from a valid zero-point kitchen.
        invalid = {"infra_error": 1, "result_valid": False, "success": 0}
        (output / "reward.json").write_text(json.dumps(invalid) + "\n")
        (output / "metrics.json").write_text(json.dumps({
            **invalid, "error_category": "verification", "error": str(error)
        }) + "\n")
        raise


if __name__ == "__main__":
    main(Path("/tests"), Path("/evidence"), Path("/data"), Path("/logs/verifier"))
