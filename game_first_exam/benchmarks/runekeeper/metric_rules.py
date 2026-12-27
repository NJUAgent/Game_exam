"""Check both the required score and the player's remaining health."""

TARGETS = {
    "spark": (42, 2, 6),
    "glyph": (43, 3, 7),
    "chain": (44, 4, 8),
    "orbit": (45, 5, 9),
    "wave": (53, 6, 10),
    "stone": (47, 7, 10),
    "ripple": (48, 8, 10),
    "ward": (49, 9, 10),
    "citadel": (100, 10, 10),
    "sentinel": (112, 11, 10),
}


def qualifies(state, family):
    _, score, hp = TARGETS[family]
    return state["score"] >= score and state["health"] >= hp


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    won = qualifies(metrics, family)
    if (
        metrics["family"] != family
        or any(type(metrics[k]) is not int for k in ("health", "score", "win"))
        or not 0 <= metrics["score"] <= final["steps"] + 1
        or not 0 <= metrics["health"] <= 10
        or metrics["win"] != int(won)
    ):
        raise ValueError("Inconsistent encounter: score or remaining health")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (metrics["health"] <= 0)
        or (final["reason"] == "policy_stop") != (won or 0 < metrics["health"] < TARGETS[family][2])
    ):
        raise ValueError("Inconsistent encounter")
