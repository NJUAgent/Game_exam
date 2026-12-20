"""Check marble counts and match sizes before awarding a win."""

# Fixed color stream, maximum remaining marbles, minimum size of one match.
TARGETS = {
    "pair": (42, 29, 3),
    "links": (47, 23, 4),
    "focus": (51, 19, 4),
    "arc": (56, 17, 4),
    "bridge": (55, 14, 4),
    "bend": (52, 10, 4),
    "spiral": (50, 6, 4),
    "orbit": (54, 2, 4),
    "lattice": (53, 1, 4),
    "jewel": (49, 0, 0),
    "cascade": (45, 0, 0),
    "canyon": (46, 0, 0),
    "vortex": (48, 0, 0),
    "eclipse": (43, 0, 0),
    "finale": (44, 0, 0),
}


def qualifies(state, family):
    _, max_left, minimum = TARGETS[family]
    return not state["lost"] and (
        state["cleared"] or (state["left"] <= max_left and state["largest"] >= minimum)
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    won = qualifies(metrics, family)
    if metrics["family"] != family or type(metrics["win"]) is not int or metrics["win"] != int(won):
        raise ValueError("Invalid chain result: challenge or win flag")
    if (
        any(
            type(metrics[k]) is not int or metrics[k] < 0
            for k in ("left", "removed", "pops", "hits", "largest")
        )
        or any(type(metrics[k]) is not bool for k in ("lost", "cleared"))
        or metrics["cleared"] != (metrics["left"] == 0)
        or (metrics["cleared"] and metrics["lost"])
    ):
        raise ValueError("Invalid chain result: marble counters or clear status")
    if (
        metrics["removed"] + metrics["left"] != 30 + metrics["hits"]
        or not metrics["pops"] <= metrics["hits"] <= final["steps"]
    ):
        raise ValueError("Invalid chain result: marble balance or hit count")
    if (
        bool(metrics["pops"]) != bool(metrics["largest"])
        or metrics["removed"] < 3 * metrics["pops"]
        or metrics["largest"] > metrics["removed"]
        or metrics["pops"] * metrics["largest"] < metrics["removed"]
    ):
        raise ValueError("Invalid chain result: match sizes")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (won or metrics["lost"])
    ):
        raise ValueError("Invalid chain result")
