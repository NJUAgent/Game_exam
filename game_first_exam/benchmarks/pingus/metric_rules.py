"""Check the rescue count against the map's population and rescue quota."""

import math
from maps import MAPS


def validate_metrics(final, instance):
    metrics = final["metrics"]
    _, quota, total = MAPS[instance["family"]]
    if (
        metrics["family"] != instance["family"]
        or metrics["tick"] != final["steps"]
        or (metrics["total"], metrics["quota"]) != (total, quota)
    ):
        raise ValueError("Unexpected map, quota or step count")
    for field in ("rescued", "lost", "frame", "limit", "tick"):
        if type(metrics[field]) is not int or metrics[field] < 0:
            raise ValueError("Invalid native count")
    if (
        metrics["rescued"] + metrics["lost"] > total
        or not 0 < metrics["limit"] <= 12000
        or metrics["frame"] > metrics["limit"]
        or (metrics["frame"] == metrics["limit"] and not metrics["over"])
    ):
        raise ValueError("Impossible state")
    win = metrics["rescued"] >= quota
    score = min(1.0, metrics["rescued"] / quota)
    if (
        metrics["win"] != int(win)
        or final["success"] != win
        or final["terminated"] is not metrics["over"]
        or (win and not metrics["over"])
        or final["truncated"]
        or metrics["fraction_rescued"] != score
        or not math.isclose(final["return"], score, abs_tol=1e-9)
    ):
        raise ValueError("Invalid rescue claim")
