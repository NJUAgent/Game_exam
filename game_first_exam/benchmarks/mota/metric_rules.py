"""Determine the tower ending and score from the final game state."""

import hashlib
import json
import math
from pathlib import Path

TRUE_END = "纯净版-TE（生命）"


def outcome(m):
    if any(type(m[k]) is not int for k in ("hp", "atk", "def")):
        raise ValueError("Invalid hero evidence")
    reached = m["floor"] == "MT50" and m["ending"] == TRUE_END
    if reached and m["hp"] > 0:
        return "WIN"
    if m["ending"] is not None or m["hp"] <= 0:
        return "LOSS"
    return "PLAY"


def score(m):
    high = m["highest"]
    if (
        type(high) is not int
        or not 1 <= high <= 50
        or m["floor"] not in {f"MT{i}" for i in range(high + 1)}
    ):
        raise ValueError("Invalid floor history")
    return 0.8 * ((high - 1) / 49) + 0.2 * (outcome(m) == "WIN")


def _verify_episode(final, path):
    """Compare the collected action log with the simulator's record of native transitions."""
    rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
    if (len(rows) < 2 or rows[0] != {"event": "start", "instance_sha256": final["instance_sha256"]}
            or rows[-1] != {"event": "final", **final}):
        raise ValueError("Missing or mismatched episode bounds")

    steps = []
    requests = set()
    rejected = 0
    for row in rows[1:-1]:
        if not isinstance(row, dict) or type(row.get("step")) is not int:
            raise ValueError("Invalid tower event")
        if row.get("event") == "request_rejected":
            if row.get("category") != "invalid_action" or row["step"] != len(steps):
                raise ValueError("Invalid rejection")
            rejected += 1
            continue
        rid = row.get("request_id")
        reward = row.get("reward")
        if (row.get("event") != "step" or row["step"] != len(steps) + 1
                or not isinstance(rid, str) or not rid or rid in requests
                or type(reward) not in (float, int) or not math.isfinite(reward) or reward < 0):
            raise ValueError("Invalid tower transition")
        requests.add(rid)
        steps.append((row["action"], reward, row["state_sha256"]))
    if len(steps) != final["steps"] or rejected != final["invalid_actions"]:
        raise ValueError("Episode length mismatch")
    if not math.isclose(math.fsum(step[1] for step in steps), final["return"], abs_tol=1e-10):
        raise ValueError("Episode reward mismatch")

    native = {k: final["metrics"][k] for k in ("highest", "floor", "ending", "hp", "atk", "def")}
    payload = json.dumps([steps, native], sort_keys=True, separators=(",", ":"), allow_nan=False)
    if hashlib.sha256(payload.encode()).hexdigest() != final["metrics"]["trace_sha256"]:
        raise ValueError("Tower trajectory or terminal state changed")


def validate_metrics(final, instance, *, episode_path="/data/episode.jsonl"):
    metrics = final["metrics"]
    if metrics["tick"] != final["steps"] or metrics["family"] != instance["family"]:
        raise ValueError("Episode identity or timing mismatch")
    expected = outcome(metrics)
    won = expected == "WIN"
    if (
        type(metrics["score"]) not in (int, float)
        or type(metrics["tick"]) is not int
        or type(metrics["win"]) is not int
        or metrics["status"] != expected
        or final["terminated"] != (expected != "PLAY")
        or final["truncated"]
        or metrics["win"] != int(won)
        or final["success"] != won
        or (not metrics["tick"] and metrics["highest"] != 1)
        or metrics["score"] != score(metrics)
        or not math.isclose(final["return"], score(metrics), abs_tol=1e-10)
    ):
        raise ValueError("Tower outcome and reported score disagree")
    _verify_episode(final, episode_path)
