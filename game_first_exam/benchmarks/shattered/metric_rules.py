"""Check the ordered native pickup evidence, quota and staircase condition."""
import math
from maps import MAPS


def validate_metrics(final, instance):
    m = final["metrics"]
    depth, quota = MAPS[instance["family"]]
    if (m["family"] != instance["family"] or m["tick"] != final["steps"]
            or (m["depth"], m["quota"]) != (depth, quota) or type(m["stairs"]) is not bool):
        raise ValueError("Unexpected floor or step count")
    cells = set()
    previous = 0
    for row in m["pickups"]:
        if (type(row["cell"]) is not int or row["cell"] < 0 or row["cell"] in cells
                or type(row["step"]) is not int or not previous < row["step"] <= final["steps"]
                or not isinstance(row["name"], str) or not row["name"]):
            raise ValueError("Invalid loot record")
        cells.add(row["cell"])
        previous = row["step"]
    win = m["stairs"] and len(cells) >= quota
    score = 1.0 if win else 0.3 * min(quota, len(cells)) / max(1, quota)
    if (m["win"] != int(win) or final["success"] != win or final["terminated"] != win
            or final["truncated"] or m["expedition_score"] != score
            or not math.isclose(final["return"], score, abs_tol=1e-9)):
        raise ValueError("Invalid expedition result")
