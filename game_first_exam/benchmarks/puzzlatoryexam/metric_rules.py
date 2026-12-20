"""Check the room sequence and require every objective in the relay."""

LEVELS = {
    "stack": [1],
    "ascent": [0],
    "inversion": [16],
    "crossing": [19],
    "delivery": [2],
    "timeline": [21],
    "reversal": [6],
    "relay": [16, 2, 6],
}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    levels = LEVELS[instance["family"]]
    levels_cleared = metrics["cleared"]
    if any(
        type(metrics[k]) is not int or metrics[k] < 0
        for k in ("win", "cleared", "level", "decisions")
    ):
        raise ValueError("Invalid counters")
    won = levels_cleared == len(levels)
    if (
        metrics["family"] != instance["family"]
        or metrics["decisions"] != final["steps"]
        or levels_cleared > min(len(levels), final["steps"])
        or type(metrics["lost"]) is not bool
        or metrics["level"] != levels[min(levels_cleared, len(levels) - 1)]
    ):
        raise ValueError("Inconsistent level progression: level or decision count")
    if (
        type(metrics["won"]) is not bool
        or won != metrics["won"]
        or (won and metrics["lost"])
        or metrics["win"] != int(won)
    ):
        raise ValueError("Inconsistent level progression: win and loss flags")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (won or metrics["lost"])
    ):
        raise ValueError("Inconsistent level progression")
