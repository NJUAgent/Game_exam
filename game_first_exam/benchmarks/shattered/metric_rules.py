"""Count distinct loot locations and check whether the scout reached the stairs."""

import math
from maps import MAPS


def validate_metrics(final, instance):
    metrics = final["metrics"]
    depth, quota = MAPS[instance["family"]]
    if (
        metrics["family"] != instance["family"]
        or metrics["tick"] != final["steps"]
        or (metrics["depth"], metrics["quota"]) != (depth, quota)
        or type(metrics["stairs"]) is not bool
    ):
        raise ValueError("Unexpected floor or step count")
    cells = set()
    previous = 0
    for row in metrics["pickups"]:
        if (
            type(row["cell"]) is not int
            or row["cell"] < 0
            or row["cell"] in cells
            or type(row["step"]) is not int
            or not previous < row["step"] <= final["steps"]
            or not isinstance(row["name"], str)
            or not row["name"]
        ):
            raise ValueError("Invalid loot record")
        cells.add(row["cell"])
        previous = row["step"]
    win = metrics["stairs"] and len(cells) >= quota
    score = 1.0 if win else 0.3 * min(quota, len(cells)) / max(1, quota)
    if (
        metrics["win"] != int(win)
        or final["success"] != win
        or final["terminated"]
        or (final["reason"] == "policy_stop") != win
        or final["truncated"]
        or metrics["expedition_score"] != score
        or not math.isclose(final["return"], score, abs_tol=1e-9)
    ):
        raise ValueError("Invalid expedition result")
