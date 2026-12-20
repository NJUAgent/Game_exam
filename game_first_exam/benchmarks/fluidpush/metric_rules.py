"""Check whether a water sample reached the goal on the assigned level."""

LEVELS = {
    "bay": 1,
    "arc": 3,
    "strait": 4,
    "shoal": 11,
    "cove": 7,
    "reef": 12,
    "glade": 6,
    "delta": 8,
    "sound": 9,
    "harbor": 10,
    "inlet": 2,
    "rapids": 5,
}


def at_goal(pixels, goal):
    # The release samples the centre of each 2x2 cell at the end of each four-frame interval.
    return any(
        sum((2 * (p // 2) + 1 - g) ** 2 for p, g in zip(point, goal)) < (0.07 * 128) ** 2
        for point in pixels
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    if (
        metrics["family"] != family
        or metrics["level"] != LEVELS[family]
        or type(metrics["win"]) is not int
    ):
        raise ValueError("Invalid native flow result: level or win flag")
    if (
        type(metrics["center"]) is not list
        or len(metrics["center"]) != 2
        or any(type(q) is not int or not 0 <= q <= 255 for q in metrics["center"])
    ):
        raise ValueError("Invalid native flow result: goal coordinates")
    if (
        type(metrics["count"]) is not int
        or not 0 <= metrics["count"] <= 65536
        or type(metrics["gap"]) is not int
        or not 0 <= metrics["gap"] <= 400
    ):
        raise ValueError("Invalid native flow result: water count or sampling interval")
    if (
        type(metrics["end"]) is not bool
        or type(metrics["won"]) is not bool
        or type(metrics["contact"]) is not bool
        or metrics["contact"] != metrics["won"]
        or metrics["end"] != (metrics["won"] or not metrics["count"])
        or (metrics["won"] and (metrics["gap"] > 11 or not metrics["count"]))
    ):
        raise ValueError("Invalid native flow result")
    won = metrics["won"]
    if (
        metrics["win"] != int(won)
        or final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != metrics["end"]
    ):
        raise ValueError("Inconsistent flow score")
