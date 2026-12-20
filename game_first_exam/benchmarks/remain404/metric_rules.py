"""Check whether both players escaped from the assigned level."""

LEVELS = {
    "escape01": [1],
    "escape02": [2],
    "escape03": [3],
    "escape04": [4],
    "escape05": [5],
    "escape09": [9],
    "escape08": [8],
    "escape11": [11],
    "escape10": [10],
    "escape06": [6],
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
