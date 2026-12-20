"""Check that an ally survived and the remaining enemy count meets the target."""

TARGETS = {
    "opening": (1, 1, 0),
    "angle": (2, 1, 0),
    "turn": (0, 1, 0),
    "fork": (4, 3, 0),
    "pass": (5, 3, 0),
    "flank": (3, 2, 0),
    "path": (7, 1, 0),
    "lure": (8, 2, 1),
    "bridge": (9, 3, 1),
    "refuge": (6, 4, 0),
    "climb": (11, 7, 4),
    "gate": (10, 6, 3),
    "citadel": (12, 9, 2),
}


def qualifies(state, family):
    return bool(state["allies"]) and len(state["rivals"]) <= TARGETS[family][2]


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    won = qualifies(metrics, family)
    cells = [(x, y) for x, y, kind, facing in metrics["allies"] + metrics["rivals"]]
    if metrics["family"] != family or type(metrics["win"]) is not int or metrics["win"] != int(won):
        raise ValueError("Inconsistent board result: scenario or win flag")
    if (
        len(cells) != len(set(cells))
        or any(not 0 <= v < 9 for p in cells for v in p)
        or not 0
        <= TARGETS[family][1] - len(metrics["rivals"])
        <= metrics["ticks"]
        <= final["steps"]
    ):
        raise ValueError("Inconsistent board result: unit positions or team sizes")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (won or not metrics["moves"])
    ):
        raise ValueError("Inconsistent board result")
