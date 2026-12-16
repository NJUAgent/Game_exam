"""Check sealed native counters against the frozen map and quota."""
import math
from maps import MAPS


def validate_metrics(final, instance):
    m = final["metrics"]
    _, quota, total = MAPS[instance["family"]]
    if (m["family"] != instance["family"] or m["tick"] != final["steps"]
            or (m["total"], m["quota"]) != (total, quota)):
        raise ValueError("Unexpected map, quota or step count")
    for field in ("rescued", "lost", "frame", "limit", "tick"):
        if type(m[field]) is not int or m[field] < 0:
            raise ValueError("Invalid native count")
    if (m["rescued"] + m["lost"] > total or not 0 < m["limit"] <= 12000
            or m["frame"] > m["limit"] or (m["frame"] == m["limit"] and not m["over"])):
        raise ValueError("Impossible state")
    win = m["rescued"] >= quota
    score = min(1.0, m["rescued"] / quota)
    if (m["win"] != int(win) or final["success"] != win or final["terminated"] is not m["over"]
            or (win and not m["over"]) or final["truncated"] or m["fraction_rescued"] != score
            or not math.isclose(final["return"], score, abs_tol=1e-9)):
        raise ValueError("Invalid rescue claim")
