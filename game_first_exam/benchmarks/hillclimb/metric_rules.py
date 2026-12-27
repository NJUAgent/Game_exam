"""Award one checkpoint per fifth of the route. Only a surviving driver earns the last one."""

# Distances are in whole metres.
GOALS = {
    "meadow": 25,
    "bank": 50,
    "saddle": 85,
    "ravine": 130,
    "crests": 180,
    "traverse": 245,
    "hills": 320,
    "ridge": 400,
    "endurance": 500,
}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    target = GOALS[instance["family"]]
    for k in ("win", "metres", "ticks", "decisions", "target"):
        if type(metrics[k]) is not int or metrics[k] < 0:
            raise ValueError("Invalid race counter")
    decisions = final["steps"]
    won = metrics["metres"] >= target and not metrics["crashed"]
    credit = min(4 + int(won), 5 * metrics["metres"] // target) / 5
    if (
        metrics["decisions"] != decisions
        or metrics["target"] != target
        or metrics["family"] != instance["family"]
    ):
        raise ValueError("Inconsistent race progress: race course or decision count")
    if (
        metrics["ticks"] > 6 * decisions
        or metrics["ticks"] < max(0, 6 * decisions - 5)
        or type(metrics["crashed"]) is not bool
        or metrics["metres"] > 1000
    ):
        raise ValueError("Inconsistent race progress: simulation time or distance")
    if metrics["win"] != won or metrics["checkpoints"] != credit or final["success"] != won:
        raise ValueError("Inconsistent race progress: checkpoint score")
    if (
        final["terminated"] != metrics["crashed"]
        or (final["reason"] == "policy_stop") != (won and not final["truncated"])
        or (
            not won and not final["truncated"] and not final["terminated"]
            and metrics["ticks"] != 6 * decisions
        )
        or (not decisions and (metrics["metres"] or metrics["crashed"]))
    ):
        raise ValueError("Inconsistent race progress")
