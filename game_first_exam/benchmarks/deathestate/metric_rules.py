"""Count occupied house cells and check the coverage target for the current parcel."""

TARGETS = [12, 28, 48, 70, 88, 106, 123, 138, 150]
LEVELS = {
    "parcel01": [1],
    "parcel02": [2],
    "parcel03": [3],
    "parcel04": [4],
    "parcel05": [5],
    "parcel06": [6],
    "parcel07": [7],
    "parcel08": [8],
    "parcel09": [9],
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
        raise ValueError("Inconsistent level progression: parcel or current level")
    if (
        type(metrics["covered"]) is not int
        or not 0 <= metrics["covered"] <= 225
        or won != (metrics["covered"] >= TARGETS[metrics["level"] - 1])
    ):
        raise ValueError("Inconsistent level progression: housing coverage")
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
