"""Score each drill using its best medal and the medal required for that drill."""

import math

from events import ATTEMPTS, LIMITS, MEDALS, PAIRS, medal_for, points


def validate_metrics(final, instance):
    metrics = final["metrics"]
    events = PAIRS[instance["family"]]
    limit = ATTEMPTS[instance["family"]]
    if (
        metrics["family"] != instance["family"]
        or len(metrics["shots"]) != 2
        or metrics["tick"] != final["steps"]
        or type(metrics["tick"]) is not int
    ):
        raise ValueError("Mismatched drill history")
    total, resolved = 0, True
    previous = 0
    for event, shots in zip(events, metrics["shots"]):
        if len(shots) > limit or (shots and not resolved):
            raise ValueError("Attempt budget or progression mismatch")
        best = 0
        for row in shots:
            if best == 1 or row["event"] != event:
                raise ValueError("Event out of order")
            # Arming, charging, releasing and travelling require separate inputs.
            if type(row["step"]) is not int or not previous + 4 <= row["step"] <= final["steps"]:
                raise ValueError("Invalid settlement step")
            previous = row["step"]
            cuts, value = row["cuts"], row["metric"]
            if cuts != dict(zip(MEDALS, LIMITS[event])):
                raise ValueError("Medal thresholds disagree with the frozen challenge")
            if (
                any(
                    type(x) not in (float, int) or not math.isfinite(x)
                    for x in [*cuts.values(), value]
                )
                or value < 0
            ):
                raise ValueError("Invalid medal measurements")
            medal = medal_for(event, value)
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
        or (resolved and previous != final["steps"])
        or final["truncated"]
    ):
        raise ValueError("Invalid result")
