"""Check collected coins and whether the ball reached the goal."""

import math

# Time in seconds, last possible physics tick, quota, total, fall plane, goal centres.
# The original single-precision clock crosses 90 seconds on tick 8101.
COURSES = {
    "goals": (
        45,
        4050,
        10,
        100,
        -0.25,
        [
            (3, 3),
            (5, 1),
            (1, 1),
            (3, -1),
            (5, -3),
            (3, -5),
            (1, -3),
            (-1, -5),
            (-3, -3),
            (-1, -1),
            (-3, 1),
            (-1, 3),
        ],
    ),
    "peasy": (120, 10802, 10, 20, -0.25, [(5, -1)]),
    "corners": (60, 5400, 50, 196, -0.25, [(2, -18)]),
    "slalom": (60, 5400, 50, 100, -0.25, [(1, -73)]),
    "four": (90, 8101, 13, 130, -0.25, [(5, -27)]),
    "zigzag": (60, 5400, 50, 178, -0.25, [(-1, -25)]),
    "easy": (90, 8101, 10, 18, -0.25, [(1, -17)]),
    "hole": (45, 4050, 20, 34, -0.25, [(1, -17)]),
    "greed": (90, 8101, 24, 220, -0.25, [(13, -13), (13, -25), (1, -25), (-11, -25), (-11, -13)]),
    "ring": (90, 8101, 30, 64, -0.3125, [(5, -1)]),
}


# Separate bonus targets keep coin collection useful after a gate opens.
TARGETS = {
    "goals": 20,
    "easy": 12,
    "peasy": 12,
    "hole": 25,
    "corners": 55,
    "four": 30,
    "greed": 45,
    "slalom": 75,
    "zigzag": 55,
    "ring": 60,
}


def score(family, coins, won):
    return 0.7 * won + 0.3 * min(coins / TARGETS[family], 1)


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def validate_metrics(final, instance):
    metrics = final["metrics"]
    seconds, last, quota, total, floor, goals = COURSES[instance["family"]]
    steps, ticks, status = final["steps"], metrics["ticks"], metrics["status"]
    if (
        metrics["family"] != instance["family"]
        or metrics["decisions"] != steps
        or status not in ("PLAY", "TIME", "GOAL", "FALL")
        or any(
            type(metrics[k]) is not int
            for k in ("win", "decisions", "ticks", "coins", "remaining_value")
        )
    ):
        raise ValueError("Invalid Neverball episode")
    if (
        not 0 <= ticks <= last
        or (ticks + 14) // 15 != steps
        or (status == "PLAY" and ticks != 15 * steps)
        or not finite(metrics["elapsed"])
        or not 0 <= metrics["elapsed"] <= seconds
        or abs(metrics["elapsed"] - ticks / 90) > 0.015
        or (metrics["elapsed"] == seconds) != (ticks == last)
    ):
        raise ValueError("Invalid game clock")
    if (
        not 0 <= metrics["coins"] <= total
        or metrics["coins"] + metrics["remaining_value"] != total
        or metrics["coins"] > ticks * 10
        or metrics["open"] is not (metrics["coins"] >= quota)
    ):
        raise ValueError("Invalid coin accounting")
    if (
        not isinstance(metrics["position"], list)
        or len(metrics["position"]) != 3
        or not all(map(finite, metrics["position"]))
    ):
        raise ValueError("Invalid ball position")
    x, y, z = metrics["position"]
    # Native goal test comes before time-out and fall-out. Each ring has
    # radius .75 and requires the entire .25-radius ball inside it.
    inside = 0 < y < 1.5 and any(math.hypot(x - gx, z - gz) < 0.500001 for gx, gz in goals)
    won = status == "GOAL"
    expected = score(metrics["family"], metrics["coins"], won)
    if (
        (won and not (metrics["open"] and inside))
        or (not won and status != ("TIME" if ticks == last else "FALL" if y < floor else "PLAY"))
        or metrics["win"] != int(won)
        or final["success"] != won
        or metrics["score"] != expected
        or not math.isclose(final["return"], expected, abs_tol=1e-10)
        or final["terminated"] != (status != "PLAY")
        or final["truncated"]
    ):
        raise ValueError("Invalid native outcome")
