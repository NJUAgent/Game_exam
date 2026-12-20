"""Determine the tower ending and score from the final game state."""

import math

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


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if metrics["tick"] != final["steps"] or metrics["family"] != instance["family"]:
        raise ValueError("Episode identity or timing mismatch")
    expected = outcome(metrics)
    won = expected == "WIN"
    if (
        metrics["status"] != expected
        or final["terminated"] != (expected != "PLAY")
        or final["truncated"]
        or metrics["win"] != int(won)
        or final["success"] != won
        or (not metrics["tick"] and metrics["highest"] != 1)
        or metrics["score"] != score(metrics)
        or not math.isclose(final["return"], score(metrics), abs_tol=1e-10)
    ):
        raise ValueError("Tower outcome and reported score disagree")
