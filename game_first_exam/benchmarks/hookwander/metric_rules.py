"""Recompute credit from ordered crystal contacts, independent of the browser."""

import math

# First crystal (already reached), target crystal and action budget.
TARGETS = {
    "ledge": (0, 1, 36),
    "ravine": (1, 2, 48),
    "needle": (2, 3, 42),
    "viaduct": (3, 4, 48),
    "archipelago": (4, 5, 72),
    "updraft": (5, 6, 120),
    "spire": (6, 7, 140),
    "staircase": (0, 2, 84),
    "relay": (1, 4, 112),
    "runway": (3, 7, 240),
    "summit": (0, 6, 256),
    "vault": (0, 7, 320),
}


def validate_metrics(final, instance):
    family = instance["family"]
    start, goal, _ = TARGETS[family]
    m = final["metrics"]
    ticks, hits = m["frames"], m["hits"]
    if (m["family"] != family or type(ticks) is not int
            or not final["steps"] <= ticks <= 60 * final["steps"]
            or type(m["falls"]) is not int or not 0 <= m["falls"] <= ticks
            or type(m["checkpoint"]) is not int or not 0 <= m["checkpoint"] <= 7
            or not isinstance(hits, list) or len(hits) > goal - start):
        raise ValueError("Invalid Wander progress or clock")
    last = 0
    for i, event in enumerate(hits, start + 1):
        if (not isinstance(event, list) or len(event) != 2 or type(event[0]) is not int
                or event[0] != i or type(event[1]) is not int or not last < event[1] <= ticks):
            raise ValueError("Invalid crystal order or contact time")
        last = event[1]
    share = len(hits) / (goal - start)
    solved = share == 1
    if (type(m["checkpoint_share"]) not in (int, float) or m["checkpoint_share"] != share
            or not math.isclose(final["return"], share, rel_tol=0, abs_tol=1e-12)
            or final["success"] != solved or final["terminated"] or final["truncated"]
            or (final["reason"] == "policy_stop") != solved):
        raise ValueError("Inconsistent checkpoint score or finish")
