"""Check the island's supplies, placed blocks and remaining health."""

TARGETS = {
    "grove": (42, 2, 0, 0, 89),
    "inlet": (44, 1, 2, 0, 89),
    "dune": (45, 2, 3, 0, 87),
    "tidal": (46, 3, 4, 0, 87),
    "palms": (43, 2, 5, 0, 83),
    "shore": (50, 5, 4, 0, 84),
    "timber": (48, 4, 6, 0, 82),
    "reef": (53, 6, 4, 1, 82),
    "camp": (54, 9, 4, 0, 79),
}


def qualifies(state, family):
    _, wood, blocks, food, hp = TARGETS[family]
    return (
        state["wood"] >= wood
        and len(state["blocks"]) >= blocks
        and state["crabs"] >= food
        and state["hp"] >= hp
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    won = qualifies(metrics, family)
    if metrics["family"] != family or type(metrics["win"]) is not int or metrics["win"] != int(won):
        raise ValueError("Invalid resource result: island or win flag")
    if (
        any(type(metrics[k]) is not int or metrics[k] < 0 for k in ("wood", "crabs"))
        or type(metrics["blocks"]) is not list
        or len(set(metrics["blocks"])) != len(metrics["blocks"])
        or len(metrics["blocks"]) > 16 * final["steps"]
        or metrics["hp"] > 100 + metrics["crabs"]
    ):
        raise ValueError("Invalid resource result: supplies or health")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (metrics["hp"] < 0)
        or (final["reason"] == "policy_stop") != won
    ):
        raise ValueError("Invalid resource result")
