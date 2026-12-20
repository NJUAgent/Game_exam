"""Check the rider's progress and score against the downhill course requirements."""

from math import isclose

TARGETS = {
    "landing": {"distance": 3000, "points": 36000},
    "ridge": {"distance": 3750, "points": 40000},
    "forest": {"distance": 3950, "points": 53500},
    "summit": {"distance": 4200, "points": 61000},
    "traverse": {"distance": 5000, "points": 64000},
}


def performance(m, family):
    target = TARGETS[family]
    return 0.45 * min(1, m["distance"] / target["distance"]) + 0.55 * min(
        1, m["points"] / target["points"]
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    steps = final["steps"]
    if metrics["family"] != family or metrics["mode"] != "board":
        raise ValueError("Course or equipment mismatch")
    for key in ("over", "grounded", "crashed"):
        if type(metrics[key]) is not bool:
            raise ValueError("Expected boolean telemetry")
    for key in ("ticks", "distance", "hp", "coins", "best", "points", "tricks", "crashes", "win"):
        if type(metrics[key]) is not int or metrics[key] < 0:
            raise ValueError("Invalid counters")
    if not 0 <= steps * 9 - metrics["ticks"] <= (8 if metrics["over"] else 0):
        raise ValueError("Capture clock mismatch")
    if (
        metrics["hp"] > 100
        or metrics["crashes"] > steps
        or (metrics["crashed"] and not metrics["crashes"])
        or (metrics["over"] and (metrics["hp"] or not metrics["crashed"]))
        or (not metrics["crashes"] and metrics["hp"] != 100)
    ):
        raise ValueError("Invalid fall or health history")
    if (
        metrics["distance"] > 20 * steps
        or metrics["coins"] > 10 * steps
        or metrics["best"] > metrics["tricks"]
        or bool(metrics["best"]) != bool(metrics["tricks"])
        or metrics["points"] != metrics["distance"] + metrics["tricks"] + 10 * metrics["coins"]
    ):
        raise ValueError("Invalid distance or score decomposition")
    score = performance(metrics, family)
    won = score == 1
    if (
        metrics["performance"] != score
        or metrics["win"] != int(won)
        or final["success"] != won
        or not isclose(final["return"], score, rel_tol=0, abs_tol=1e-10)
        or final["terminated"] != metrics["over"]
        or final["truncated"]
    ):
        raise ValueError("Invalid run result")
