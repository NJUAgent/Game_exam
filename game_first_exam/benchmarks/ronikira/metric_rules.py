"""Check that both cats completed the required levels in order."""

LEVELS = {
    "duet": [1],
    "relay": [7],
    "switchback": [20],
    "crossroads": [26, 39],
    "marathon": [17, 23, 29],
    "pivot": [3, 10, 14, 18],
    "cascade": [4, 9, 13, 22, 37],
    "vault": [2, 8, 15, 19, 24],
    "labyrinth": [6, 16, 21, 25, 38],
    "gauntlet": [5, 11, 12, 27, 28],
    "endurance": [31, 32, 33, 34, 35, 36, 40, 30],
}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    levels = LEVELS[instance["family"]]
    levels_cleared = metrics["cleared"]
    if any(
        type(metrics[k]) is not int or metrics[k] < 0
        for k in ("win", "cleared", "level", "swipes", "coins", "total")
    ):
        raise ValueError("Invalid counters")
    won = levels_cleared == len(levels)
    if (
        metrics["family"] != instance["family"]
        or metrics["swipes"] != final["steps"]
        or levels_cleared > min(len(levels), final["steps"])
        or type(metrics["lost"]) is not bool
        or metrics["level"] != levels[min(levels_cleared, len(levels) - 1)]
    ):
        raise ValueError("Inconsistent level progression: level or swipe count")
    if (
        not 0 < metrics["total"]
        or metrics["coins"] > metrics["total"]
        or won != (metrics["coins"] == metrics["total"])
        or (won and metrics["lost"])
        or metrics["win"] != int(won)
    ):
        raise ValueError("Inconsistent level progression: coins or level outcome")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (won or metrics["lost"])
    ):
        raise ValueError("Inconsistent level progression")
