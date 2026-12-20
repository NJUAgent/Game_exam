"""Check card recovery and account for oxygen running out on the last pickup."""

import math

TARGETS = {44: 1, 33: 2, 23: 3, 61: 3, 747: 4, 90: 5, 66: 6, 9: 5, 459: 7, 968: 9}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    count, goal = metrics["collected"], TARGETS[instance["seed"]]
    if (
        metrics["family"] != instance["family"]
        or metrics["tick"] != final["steps"]
        or metrics["target"] != goal
    ):
        raise ValueError("Mission mismatch")
    if any(
        type(metrics[k]) is not int
        for k in ("target", "collected", "tick", "frames", "oxygen", "win")
    ):
        raise ValueError("Invalid counters")
    if (
        not 0 <= count <= goal
        or not metrics["tick"] <= metrics["frames"] <= 20 * metrics["tick"]
        or metrics["oxygen"] < 0
    ):
        raise ValueError("Invalid card count, frame count or oxygen level")
    win = metrics["outcome"] == "won"
    # The native scene processes pickups before the oxygen clock. Its 60 Hz
    # accumulator ticks every 121 frames, with 15 starting units, an extra
    # tick to expire at zero and three more ticks per oxygen bubble.
    expiry = (
        metrics["outcome"] == "lost"
        and metrics["oxygen"] == 0
        and metrics["frames"] >= 16 * 121
        and (metrics["frames"] - 16 * 121) % (3 * 121) == 0
    )
    if metrics["outcome"] not in ("won", "lost", "active") or (
        win != (count == goal) and not expiry
    ):
        raise ValueError("Invalid mission outcome")
    if (
        metrics["win"] != int(win)
        or final["success"] != win
        or final["truncated"]
        or (final["terminated"] != (metrics["outcome"] != "active"))
    ):
        raise ValueError("Invalid mission verdict")
    score = 1.0 if win else count / (2 * goal)
    if metrics["recovery"] != score or not math.isclose(
        final["return"], score, rel_tol=0, abs_tol=1e-12
    ):
        raise ValueError("Recovery score mismatch")
