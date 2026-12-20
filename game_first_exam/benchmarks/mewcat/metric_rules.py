"""Require every board in the course to be cleared in order."""

LEVELS = {
    "board01": [1],
    "board06": [6],
    "board02": [2, 5],
    "board03": [3, 8, 9],
    "board05": [5, 7, 4],
    "board08": [8, 3, 7, 4],
    "board09": [9, 2, 5, 8, 7],
    "board07": [7, 1, 4, 3, 6, 9, 8],
    "board04": [1, 6, 2, 3, 5, 8, 9, 7, 4],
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
