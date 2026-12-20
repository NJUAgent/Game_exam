"""Check whether the player reached the exit alive in the assigned room."""

from math import isfinite

ROOMS = {f"room{n:02}": n for n in range(1, 22)}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    x, y = metrics["feet"]
    ex, ey = metrics["exit"]
    won = not metrics["lost"] and abs(x - ex) < 15 and abs(y - ey) < 24
    if (
        metrics["family"] != family
        or type(metrics["room"]) is not int
        or metrics["room"] != ROOMS[family]
    ):
        raise ValueError("Invalid portal traversal result: room number")
    if (
        type(metrics["win"]) is not int
        or metrics["win"] != int(won)
        or type(metrics["lost"]) is not bool
        or type(metrics["frames"]) is not int
        or not final["steps"] <= metrics["frames"] <= 12 * final["steps"]
    ):
        raise ValueError("Invalid portal traversal result: outcome or elapsed frames")
    if (
        not all(type(v) in (float, int) and isfinite(v) for v in (x, y, ex, ey))
        or ex % 24 != 12
        or ey % 24
        or not (0 < ex < 624 and 0 < ey <= 336)
    ):
        raise ValueError("Invalid portal traversal result: portal coordinates")
    if (
        final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (won or metrics["lost"])
    ):
        raise ValueError("Invalid portal traversal result")
