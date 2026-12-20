"""Verify boss damage and distinguish a finished fight from a budget cutoff."""

import json
import math
import re
from pathlib import Path


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _verify_budget_trace(final, episode_path):
    """Check that the simulator logged each accepted input exactly once."""
    if (
        final.get("reason") not in ("time_limit", "step_limit")
        or final.get("end_source") != "budget"
        or final.get("result_valid") is not True
        or final.get("finalized") is not True
    ):
        raise ValueError("unfinished fight without a valid budget cutoff: cutoff status")
    if (
        final.get("error") is not None
        or final.get("error_category") is not None
        or final.get("sim_error") != 0
    ):
        raise ValueError("unfinished fight without a valid budget cutoff: simulator error flags")
    if (
        final.get("success") is not False
        or final.get("terminated") is not False
        or final.get("truncated") is not False
        or type(final.get("steps")) is not int
        or final["steps"] < 1
    ):
        raise ValueError("unfinished fight without a valid budget cutoff")
    if final["reason"] == "time_limit" and final["elapsed_seconds"] < 600:
        raise ValueError("premature time cutoff")
    if final["reason"] == "step_limit" and final["steps"] != final["max_steps"]:
        raise ValueError("premature step cutoff")

    records = [json.loads(line) for line in Path(episode_path).read_text().splitlines()]
    if (
        len(records) < 3
        or records[0] != {"event": "start", "instance_sha256": final["instance_sha256"]}
        or records[-1] != {"event": "final", **final}
    ):
        raise ValueError("missing or mismatched episode bounds")
    ids = set()
    rewards = []
    rejected = 0
    for row in records[1:-1]:
        if not isinstance(row, dict):
            raise ValueError("invalid episode record")
        if row.get("event") == "request_rejected":
            if row.get("category") != "invalid_action" or row.get("step") != len(rewards):
                raise ValueError("unexpected request rejection")
            rejected += 1
            continue
        request_id = row.get("request_id")
        if (
            row.get("event") != "step"
            or row.get("step") != len(rewards) + 1
            or not isinstance(request_id, str)
            or not request_id
            or request_id in ids
        ):
            raise ValueError("incomplete or invalid budget trace: step or request ID")
        if not isinstance(row.get("action"), str) or not row["action"]:
            raise ValueError("incomplete or invalid budget trace: recorded action")
        if (
            not isinstance(row.get("state_sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", row["state_sha256"])
            or not _number(row.get("reward"))
        ):
            raise ValueError("incomplete or invalid budget trace")
        ids.add(request_id)
        rewards.append(row["reward"])
    if (
        len(rewards) != final["steps"]
        or rejected != final["invalid_actions"]
        or not math.isclose(math.fsum(rewards), final["return"], rel_tol=1e-8, abs_tol=1e-8)
    ):
        raise ValueError("budget trace does not match final totals")


def validate_metrics(final, instance, *, episode_path="/data/episode.jsonl"):
    metrics = final["metrics"]
    if set(metrics) != {"win", "boss_damage", "outcome", "seconds", "player_hp"}:
        raise ValueError("wrong metric keys")
    if type(metrics["win"]) is not int or metrics["win"] not in (0, 1):
        raise ValueError("invalid win")
    if not _number(metrics["boss_damage"]) or not 0 <= metrics["boss_damage"] <= 1:
        raise ValueError("invalid boss_damage")
    if not all(_number(metrics[k]) and metrics[k] >= 0 for k in ("seconds", "player_hp")):
        raise ValueError("invalid seconds or player_hp")
    if metrics["outcome"] is None:
        if metrics["win"] or not metrics["player_hp"]:
            raise ValueError("inconsistent unfinished fight")
        _verify_budget_trace(final, episode_path)
    elif metrics["outcome"] not in ("win", "loss", "timeout"):
        raise ValueError("invalid outcome")
    if bool(metrics["win"]) != (metrics["outcome"] == "win"):
        raise ValueError("win disagrees with native outcome")
    if final["success"] != (bool(metrics["win"]) and not final["sim_error"]):
        raise ValueError("inconsistent success")
