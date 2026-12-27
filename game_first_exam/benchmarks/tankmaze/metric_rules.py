"""Recreate the map and opponent draw, then score the player's share of the match."""

import math
import random

MODES = ("ROOKIE", "REGULAR", "VETERAN")
MAPS = ("CROSSROADS", "BUNKERS", "PINWHEEL", "GAUNTLET")
FAMILIES = (
    ("debut", "circuit", "corners", "gates"),
    ("sprint", "escort", "patrol", "rally"),
    ("chase", "series", "streak", "champion"),
)
# The gameplay stream is attached to the difficulty/map pair.
STREAMS = ((47, 48, 49, 28), (62, 63, 64, 1), (77, 78, 79, 1))


def schedule(seed):
    rng = random.Random(seed)
    result = {}
    for mode, group in enumerate(FAMILIES):
        maps = list(range(len(MAPS)))
        rng.shuffle(maps)
        for family, layout in zip(group, maps):
            result[family] = (mode, layout, STREAMS[mode][layout])
    return result


# Additional maps have an independent suite. IDs 0–3 still refer to the
# original catalog, in the same order and with the same streams as before.
EXTRA_MAPS = ("SLALOM", "VIADUCT", "CITADEL", "FORK")
EXPANSION = {
    f"{name.lower()}-{tier.lower()}": (mode, len(MAPS) + index, 101 + 10 * mode + index)
    for mode, tier in enumerate(MODES)
    for index, name in enumerate(EXTRA_MAPS)
}
TARGETS = {**schedule(42), **EXPANSION}


def score_share(state):
    total = state["points"] + state["against"]
    denominator = total if state["ended"] else max(10, total)
    return state["points"] / denominator if denominator else 0.0


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    mode, layout, _ = TARGETS[family]
    if (
        metrics["family"] != family
        or metrics["mode"] != MODES[mode]
        or metrics["maze"] != (MAPS + EXTRA_MAPS)[layout]
    ):
        raise ValueError("Invalid duel outcome: opponent or map")
    if (
        any(type(metrics[k]) is not int or not 0 <= metrics[k] <= 10 for k in ("points", "against"))
        or metrics["points"] + metrics["against"] > min(19, final["steps"])
        or type(metrics["clock"]) not in (int, float)
        or not 0 <= metrics["clock"] <= 120
        or metrics["clock"] + final["steps"] < 120 - 1e-8
    ):
        raise ValueError("Invalid duel outcome: score or match clock")
    if (
        type(metrics["ended"]) is not bool
        or metrics["ended"]
        != (metrics["clock"] == 0 or max(metrics["points"], metrics["against"]) == 10)
        or final["truncated"]
        or final["terminated"] != metrics["ended"]
    ):
        raise ValueError("Invalid duel outcome")
    share = score_share(metrics)
    if (
        type(metrics["score_share"]) not in (int, float)
        or metrics["score_share"] != share
        or type(metrics["win"]) is not int
        or metrics["win"] != int(share == 1)
        or final["success"] != (share == 1)
        or not math.isclose(final["return"], share, rel_tol=0, abs_tol=1e-12)
    ):
        raise ValueError("Invalid score share")
