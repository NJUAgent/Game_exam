"""Require all pieces to be placed and the game to report a successful build."""

# Native level, piece stream, required block count.
TARGETS = {
    "planet": (1, 42, 10),
    "crescent": (2, 42, 15),
    "cathedral": (3, 42, 18),
    "spire": (4, 42, 12),
    "palm": (5, 42, 12),
    "compass": (6, 42, 12),
    "wings": (7, 42, 12),
    "cluster": (8, 42, 12),
    "turbine": (9, 42, 12),
    "beacon": (10, 42, 15),
    "rotor": (11, 42, 15),
    "lighthouse": (12, 15, 15),
}


def qualifies(state, family):
    return state["result"] == 1 and state["placed"] == state["total"] == TARGETS[family][2]


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    won = qualifies(metrics, family)
    if metrics["family"] != family or type(metrics["win"]) is not int or metrics["win"] != int(won):
        raise ValueError("Invalid placement result: challenge or win flag")
    if (
        any(type(metrics[k]) is not int for k in ("placed", "total", "result"))
        or metrics["total"] != TARGETS[family][2]
        or metrics["result"] not in (-1, 0, 1)
    ):
        raise ValueError("Invalid placement result: piece counters")
    if (
        not 0 <= metrics["placed"] <= min(metrics["total"], final["steps"])
        or (metrics["result"] == 1 and not won)
        or (metrics["placed"] == metrics["total"] and metrics["result"] == 0)
    ):
        raise ValueError("Invalid placement result: placement result")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (metrics["result"] != 0)
    ):
        raise ValueError("Invalid placement result")
