"""Read the trusted seal, never the mutable main workspace."""

import json
from pathlib import Path
from adapter import instance_digest, PROTOCOL
from tournament import load, run


def grade(path, instance, out):
    entry = json.loads(path.read_text())
    if (
        entry["instance_sha256"] != instance_digest(instance)
        or entry["protocol"] != PROTOCOL
        or entry["sealed"] is not True
        or type(entry["practice_ticks"]) is not int
        or not 0 <= entry["practice_ticks"] <= 450000
    ):
        raise ValueError("bad evidence")
    if entry["source"] == "" and entry["sha256"] is None:
        return dict(
            success=0,
            steps=0,
            native_metrics={"weighted_win_rate": 0},
            primary_score=0,
            status="NO_ENTRY",
        )
    result = run([load(path)], out / "solo")
    metrics = result["scores"]
    return dict(
        success=int(not metrics["technical_losses"]),
        steps=12,
        native_metrics=metrics,
        primary_score=metrics["weighted_win_rate"],
        status="GRADED",
    )


if __name__ == "__main__":
    out = Path("/logs/verifier")
    try:
        metrics = grade(Path("/data/entry.json"), Path("/tests/instance.json"), out)
        metrics.update(
            infra_error=0, result_valid=True, primary_metric="weighted_win_rate"
        )
    except Exception as error:
        (out / "metrics.json").write_text(
            json.dumps(
                dict(success=0, infra_error=1, result_valid=False, error=str(error))
            )
        )
        raise
    entry = json.loads(Path("/data/entry.json").read_bytes())
    final = {
        "schema": PROTOCOL, "benchmark": "rtsarena", "family": "duel",
        "instance_sha256": entry["instance_sha256"], "submission_sha256": entry["sha256"],
        "metrics": metrics["native_metrics"], "result_valid": True,
        "steps": metrics["steps"], "success": metrics["success"], "reason": metrics["status"],
    }
    (out / "final.json").write_text(json.dumps(final, indent=2, allow_nan=False))
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False))
    rewards = {key: metrics[key] for key in ("success", "steps", "primary_score", "infra_error")}
    rewards.update(result_valid=1, graded_by_submission=1)
    (out / "reward.json").write_text(json.dumps(rewards, allow_nan=False))
    (out / "reward.txt").write_text(str(metrics["primary_score"]) + "\n")
