"""Recompute GameDojo damage and sparse rewards from sealed simulator evidence."""

import hashlib
import json
import math
import re
from pathlib import Path


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _verify_trace(final, episode_path, terminal_reward):
    """Bind every accepted input, reward and native state to this fight."""
    records = [json.loads(line) for line in Path(episode_path).read_text().splitlines()]
    if (
        len(records) < 3
        or records[0] != {"event": "start", "instance_sha256": final["instance_sha256"]}
        or records[-1] != {"event": "final", **final}
    ):
        raise ValueError("missing or mismatched episode bounds")

    ids = set()
    steps = []
    rejected = 0
    for row in records[1:-1]:
        if not isinstance(row, dict) or type(row.get("step")) is not int:
            raise ValueError("invalid episode record")
        if row.get("event") == "request_rejected":
            if row.get("category") != "invalid_action" or row["step"] != len(steps):
                raise ValueError("unexpected request rejection")
            rejected += 1
            continue
        request_id = row.get("request_id")
        if (
            row.get("event") != "step"
            or row["step"] != len(steps) + 1
            or not isinstance(request_id, str)
            or not request_id
            or request_id in ids
        ):
            raise ValueError("incomplete or invalid step or request ID")
        if not isinstance(row.get("action"), str) or not row["action"]:
            raise ValueError("missing recorded action")
        if not isinstance(row.get("state_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", row["state_sha256"]):
            raise ValueError("invalid state fingerprint")
        expected = terminal_reward if row["step"] == final["steps"] else 0.0
        if not _number(row.get("reward")) or row["reward"] != expected:
            raise ValueError("step reward disagrees with native sparse reward")
        ids.add(request_id)
        steps.append((row["action"], row["reward"], row["state_sha256"]))

    if not steps or len(steps) != final["steps"] or rejected != final["invalid_actions"]:
        raise ValueError("episode does not match final counts")
    metrics = final["metrics"]
    payload = [steps, metrics["boss_hp"], metrics["boss_max_hp"]]
    encoded = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode()
    if hashlib.sha256(encoded).hexdigest() != metrics["trace_sha256"]:
        raise ValueError("actions, states or boss HP disagree with the sealed trace")


def validate_metrics(final, instance, *, episode_path="/data/episode.jsonl"):
    metrics = final["metrics"]
    if set(metrics) != {"win", "boss_damage", "outcome", "seconds", "player_hp",
                       "boss_hp", "boss_max_hp", "trace_sha256"}:
        raise ValueError("wrong metric keys")
    if type(metrics["win"]) is not int or metrics["win"] not in (0, 1):
        raise ValueError("invalid win")
    if not all(_number(metrics[k]) and metrics[k] >= 0 for k in ("seconds", "player_hp")):
        raise ValueError("invalid seconds or player_hp")
    hp, maximum = metrics["boss_hp"], metrics["boss_max_hp"]
    if not _number(hp) or not _number(maximum) or maximum <= 0 or hp > maximum:
        raise ValueError("invalid native boss HP")
    # UnifiedEnv.verifier rounds damage and loss reward separately from the raw fraction.
    fraction = 1 - max(hp, 0) / maximum
    if not _number(metrics["boss_damage"]) or metrics["boss_damage"] != round(fraction, 4):
        raise ValueError("boss_damage disagrees with native boss HP")

    outcome = metrics["outcome"]
    won = outcome == "win"
    if bool(metrics["win"]) != won or final["success"] is not won or (won and hp > 0):
        raise ValueError("win disagrees with native outcome or boss HP")
    if outcome is None:
        if final["reason"] not in ("time_limit", "step_limit") or not metrics["player_hp"]:
            raise ValueError("unfinished fight without a valid budget cutoff")
        if final["reason"] == "time_limit" and final["elapsed_seconds"] < 600:
            raise ValueError("premature time cutoff")
        if final["reason"] == "step_limit" and final["steps"] != instance["max_steps"]:
            raise ValueError("premature step cutoff")
        reward = 0.0
    elif outcome in ("win", "loss", "timeout"):
        reason = "native_truncated" if outcome == "timeout" else "native_terminated"
        if final["reason"] != reason or final["truncated"] != (outcome == "timeout"):
            raise ValueError("native outcome disagrees with termination")
        reward = 1.0 if won else round(-1.0 + fraction, 4)
    else:
        raise ValueError("invalid outcome")
    if final["return"] != reward:
        raise ValueError("return disagrees with native sparse reward")
    _verify_trace(final, episode_path, reward)
