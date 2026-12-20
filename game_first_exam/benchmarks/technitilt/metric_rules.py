"""Combine defeated bosses and table points to score a pinball run."""

import math

STARTING_TABLE = {"prism": 0, "arc": 1}
BOSS_HP = (1000, 1400, 1800, 3000, 5000)


def defeated(state):
    return state["rank"] + int(state["phase"] in ("transition", "win"))


def score(state):
    return (12 * defeated(state) + 40 * min(1, state["points"] / 50000)) / 100


def validate_metrics(final, instance):
    metrics = final["metrics"]
    phase, rank, hp, points = (metrics[k] for k in ("phase", "rank", "hp", "points"))
    if (
        metrics["family"] != instance["family"]
        or metrics["family"] not in STARTING_TABLE
        or phase not in ("launch", "battle", "aim", "transition", "pick", "win", "lose")
    ):
        raise ValueError("Invalid native pinball counters: table or phase")
    if (
        type(rank) is not int
        or not 0 <= rank < len(BOSS_HP)
        or type(hp) not in (int, float)
        or not 0 <= hp <= BOSS_HP[rank]
    ):
        raise ValueError("Invalid native pinball counters: boss rank or health")
    if (
        (hp == 0) != (phase in ("transition", "win"))
        or (phase == "win" and rank != 4)
        or (phase == "transition" and rank == 4)
    ):
        raise ValueError("Invalid native pinball counters: boss transition")
    if (
        type(metrics["coreBalls"]) is not int
        or metrics["coreBalls"] < 0
        or (phase == "lose" and metrics["coreBalls"] != 0)
    ):
        raise ValueError("Invalid native pinball counters: remaining balls")
    if type(points) not in (int, float) or not math.isfinite(points) or points < 0:
        raise ValueError("Invalid native pinball counters")
    value = score(metrics)
    if (
        type(metrics["bosses_defeated"]) is not int
        or metrics["bosses_defeated"] != defeated(metrics)
        or type(metrics["win"]) is not int
        or metrics["win"] != int(value == 1)
        or metrics["pinball_score"] != value
    ):
        raise ValueError("Inconsistent pinball score: boss count or table score")
    if (
        final["success"] != (value == 1)
        or not math.isclose(final["return"], value, abs_tol=1e-10)
        or final["truncated"]
        or final["terminated"] != (phase in ("win", "lose"))
    ):
        raise ValueError("Inconsistent pinball score")
