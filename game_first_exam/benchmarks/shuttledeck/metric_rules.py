"""Check the destination, minerals and shield remaining at the end of the trip."""

TARGETS = {
    "tenadu": (0, 2, 1),
    "nurosto": (1, 4, 1),
    "worlax": (2, 5, 1),
    "mektrov": (3, 6, 1),
    "cytoxia": (4, 7, 1),
    "broggendor": (5, 9, 1),
    "voitec": (6, 10, 2),
    "helion": (7, 11, 1),
    "earth": (8, 12, 1),
    "yonzi": (9, 13, 1),
    "streva": (10, 16, 1),
    "lumatorr": (11, 16, 2),
    "desela": (12, 20, 3),
    "korva": (13, 14, 2),
}


def qualifies(state, family):
    planet, ore, shield = TARGETS[family]
    return (
        state["scene"] == (5 if planet == 13 else 3)
        and state["minerals"] >= ore
        and state["shield"] >= shield
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    level = TARGETS[family][0]
    won = qualifies(metrics, family)
    # A lethal rock ends the half-second action before its final tick.
    completed = final["steps"] - (1 if metrics["scene"] == 4 else 0)
    if (
        any(type(metrics[k]) is not int for k in ("win", "scene", "tick", "minerals", "shield"))
        or metrics["family"] != family
        or metrics["scene"] not in (2, 4, 5 if level == 13 else 3)
        or (metrics["scene"] == 4) != (metrics["shield"] <= 0)
    ):
        raise ValueError("Inconsistent flight result: destination scene")
    if (
        metrics["shield"] > 3 + max(0, level - 7)
        or not 0 <= metrics["minerals"] <= 7 * metrics["tick"]
        or metrics["tick"] != max(0, completed - 2)
        or (metrics["scene"] in (3, 5)) != (metrics["tick"] == 21 + 2 * level)
        or metrics["win"] != int(won)
    ):
        raise ValueError("Inconsistent flight result: resources or flight status")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (metrics["scene"] != 2)
    ):
        raise ValueError("Inconsistent flight result")
