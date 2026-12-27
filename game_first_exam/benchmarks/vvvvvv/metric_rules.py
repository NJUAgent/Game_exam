"""Check the checkpoint sequence, trinket collection and survival bonus."""

import math


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if metrics["tick"] != final["steps"] or metrics["family"] != instance["family"]:
        raise ValueError("Episode identity or timing mismatch")
    hits = metrics["gate_frames"]
    if (
        type(hits) is not list
        or len(hits) > 9
        or any(type(t) is not int or not 1 <= t <= 2 * final["steps"] for t in hits)
        or any(x >= y for x, y in zip(hits, hits[1:]))
    ):
        raise ValueError("Invalid checkpoint history")
    if (
        type(metrics["trinkets"]) is not int
        or metrics["trinkets"] not in (0, 1)
        or type(metrics["dying"]) is not int
        or type(metrics["deaths"]) is not int
        or metrics["deaths"] < 0
    ):
        raise ValueError("Invalid native counters")
    died = metrics["dying"] > 0 or metrics["deaths"] > 0
    ended = died or metrics["trinkets"] == 1
    won = not died and metrics["trinkets"] == 1 and len(hits) == 9
    expected = "WIN" if won else "LOSS" if ended else "PLAY"
    score = (len(hits) + int(won)) / 10
    if (
        metrics["status"] != expected
        or final["terminated"] != ended
        or final["truncated"]
        or metrics["win"] != int(won)
        or final["success"] != won
        or metrics["progress"] != score
        or not math.isclose(final["return"], score, abs_tol=1e-12)
    ):
        raise ValueError("Native outcome and reported progress disagree")
