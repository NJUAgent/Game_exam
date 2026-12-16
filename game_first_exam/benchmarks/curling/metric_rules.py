"""Recover the best admissible medal per round from the sealed event sequence."""
import math

from events import PAIRS, points


def validate_metrics(final, instance):
    m = final["metrics"]
    events = PAIRS[instance["family"]]
    limit = instance["max_steps"] // 2
    if (m["family"] != instance["family"] or len(m["shots"]) != 2 or
            m["tick"] != final["steps"] or sum(map(len, m["shots"])) != final["steps"]):
        raise ValueError("Mismatched drill history")
    total, resolved = 0, True
    for event, shots in zip(events, m["shots"]):
        if len(shots) > limit or (shots and not resolved):
            raise ValueError("Attempt budget or progression mismatch")
        best = 0
        for row in shots:
            if best == 1 or row["event"] != event:
                raise ValueError("Event out of order")
            cuts, value = row["cuts"], row["metric"]
            if (any(type(x) not in (float, int) or not math.isfinite(x) for x in [*cuts.values(), value])
                    or value < 0 or not 0 < cuts["gold"] < cuts["silver"] < cuts["bronze"]):
                raise ValueError("Invalid medal measurements")
            medal = next((name for name in ("gold", "silver", "bronze") if value <= cuts[name]), "none")
            if medal != row["medal"]:
                raise ValueError("Medal disagrees with native metric")
            best = max(best, points(event, medal))
        resolved = best == 1 or len(shots) == limit
        total += best / 2
    if (m["medal_score"] != total or final["return"] != total or final["success"] != (total == 1)
            or m["win"] != int(total == 1) or final["terminated"] != resolved or final["truncated"]):
        raise ValueError("Invalid result")
