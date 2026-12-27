"""Score each drill using its best medal and the medal required for that drill."""

import math

from events import PAIRS, points


def validate_metrics(final, instance):
    metrics = final["metrics"]
    events = PAIRS[instance["family"]]
    limit = instance["max_steps"] // 2
    if (
        metrics["family"] != instance["family"]
        or len(metrics["shots"]) != 2
        or metrics["tick"] != final["steps"]
        or sum(map(len, metrics["shots"])) != final["steps"]
    ):
        raise ValueError("Mismatched drill history")
    total, resolved = 0, True
    for event, shots in zip(events, metrics["shots"]):
        if len(shots) > limit or (shots and not resolved):
            raise ValueError("Attempt budget or progression mismatch")
        best = 0
        for row in shots:
            if best == 1 or row["event"] != event:
                raise ValueError("Event out of order")
            cuts, value = row["cuts"], row["metric"]
            if (
                any(
                    type(x) not in (float, int) or not math.isfinite(x)
                    for x in [*cuts.values(), value]
                )
                or value < 0
                or not 0 < cuts["gold"] < cuts["silver"] < cuts["bronze"]
            ):
                raise ValueError("Invalid medal measurements")
            medal = next(
                (name for name in ("gold", "silver", "bronze") if value <= cuts[name]), "none"
            )
            if medal != row["medal"]:
                raise ValueError("Medal disagrees with native metric")
            best = max(best, points(event, medal))
        resolved = best == 1 or len(shots) == limit
        total += best / 2
    if (
        metrics["medal_score"] != total
        or final["return"] != total
        or final["success"] != (total == 1)
        or metrics["win"] != int(total == 1)
        or final["terminated"]
        or (final["reason"] == "policy_stop") != resolved
        or final["truncated"]
    ):
        raise ValueError("Invalid result")
