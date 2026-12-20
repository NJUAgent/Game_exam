"""Check island visits, mural order and portal crossings before scoring the route."""

import math

GOALS = {"meadow": 3, "sun": 4, "leaf": 5, "harmony": 6, "stars": 7}
OUTER = {
    "tree": (26, 5, -14, 7),
    "temple": (-24, 10, -20, 8),
    "koi": (18, 8, 22, 7),
    "meadow": (-14, 3, 18, 6),
    "windmill": (-30, 8, 4, 6),
    "crystal": (34, 13, 4, 5),
    "lookout": (2, 14, -30, 5),
    "stepping": (14, 11, -26, 3.5),
}
CHIMES = {
    "sun": (-27.4, 9.6, 6.2),
    "leaf": (0.4, 15.6, -27.8),
    "moon": (4.6, 1.6, 3.6),
    "wave": (31.8, 14.6, 6.4),
    "star": (-12.2, 4.6, 15.6),
}
ORDER = tuple(CHIMES)
ISLANDS = {
    "home",
    "tree",
    "temple",
    "koi",
    "meadow",
    "windmill",
    "crystal",
    "lookout",
    "stepping",
    "bonus",
}


def point(value):
    if (
        not isinstance(value, list)
        or len(value) != 3
        or any(type(v) not in (int, float) or not math.isfinite(v) for v in value)
    ):
        raise ValueError("Invalid 3D position")
    return value


def performance(family, visits, best, bonus):
    return round(0.20 * min(1, visits / GOALS[family]) + 0.10 * best + 0.30 * bonus, 10)


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    steps = final["steps"]
    if (
        metrics["family"] != family
        or type(metrics["ticks"]) is not int
        or metrics["ticks"] != 30 + 6 * steps
        or type(metrics["falls"]) is not int
        or not 0 <= metrics["falls"] <= steps
        or not isinstance(metrics["notes"], list)
        or len(metrics["notes"]) > steps
    ):
        raise ValueError("Invalid action or clock data")
    pos = point(metrics["position"])
    if metrics["island"] is not None and metrics["island"] not in ISLANDS:
        raise ValueError("Invalid supporting island")
    seen = set()
    previous = 0
    if not isinstance(metrics["visits"], list):
        raise ValueError("Invalid landing history")
    for landing in metrics["visits"]:
        name, step = landing["name"], landing["step"]
        if (
            type(step) is not int
            or not previous < step <= steps
            or name not in OUTER
            or name in seen
        ):
            raise ValueError("Invalid island visit")
        x, y, z, radius = OUTER[name]
        px, py, pz = point(landing["position"])
        if abs(py - y) > 1e-5 or math.hypot(px - x, pz - z) > radius + 1e-5:
            raise ValueError("Missing surface contact")
        seen.add(name)
        previous = step
    if metrics["island"] in OUTER and metrics["island"] not in seen:
        raise ValueError("Missing final landing")
    progress = previous = best = 0
    for note in metrics["notes"]:
        name, step = note["name"], note["step"]
        if (
            type(step) is not int
            or not previous < step <= steps
            or name not in CHIMES
            or math.dist(point(note["position"]), CHIMES[name]) > 3.00000001
        ):
            raise ValueError("Invalid chime contact")
        previous = step
        if progress == 5:
            # The final route is still active until the portal has been entered.
            if note["type"] != "replay":
                raise ValueError("Unexpected post-melody interaction")
            continue
        correct = name == ORDER[progress]
        if note["type"] != ("correct" if correct else "wrong"):
            raise ValueError("Wrong mural transition")
        progress = progress + 1 if correct else 0
        best = max(best, progress)
    if type(metrics["best_progress"]) is not int or metrics["best_progress"] != best:
        raise ValueError("Invalid best sequence")
    if (
        type(metrics["progress"]) is not int
        or metrics["progress"] != progress
        or metrics["open"] is not (progress == 5)
    ):
        raise ValueError("Invalid portal or melody state")
    crossed = metrics["crossing"] is not None
    if metrics["bonus"] is not crossed:
        raise ValueError("Inconsistent bonus island state")
    if crossed and (
        progress != 5
        or math.dist(point(metrics["crossing"]), (-5.2, 2.1, 3.4)) > 1.70000001
        or math.dist(pos, (1.5, 90.6, 1.5)) > 1.1
    ):
        raise ValueError("Invalid portal crossing")
    score = performance(family, len(seen), best, crossed)
    won = score == 1
    if (
        type(metrics["win"]) is not int
        or metrics["win"] != int(won)
        or final["success"] != won
        or type(metrics["performance"]) not in (int, float)
        or metrics["performance"] != score
        or not math.isclose(final["return"], score, abs_tol=1e-8)
        or final["terminated"] != crossed
        or final["truncated"]
    ):
        raise ValueError("Invalid terminal state or score")
