"""Check the flight result and recompute the landing score for this scenario."""

import math

from instance_schema import landing_score


def validate_metrics(final, instance):
    metrics = final["metrics"]
    for field in ("main_burns", "side_burns", "fuel_used", "win"):
        if type(metrics[field]) is not int or metrics[field] < 0:
            raise ValueError("Invalid integer metric: " + field)
    if (
        metrics["main_burns"] + metrics["side_burns"] > final["steps"]
        or metrics["fuel_used"] != 10 * metrics["main_burns"] + metrics["side_burns"]
    ):
        raise ValueError("Inconsistent fuel accounting")
    for key in (
        "offset",
        "score",
        "last_reward",
        "landing_score",
        "approach_speed",
        "approach_tilt",
    ):
        if key.startswith("approach_") and metrics[key] is None:
            continue
        if (
            type(metrics[key]) not in (int, float)
            or not math.isfinite(metrics[key])
            or (key.startswith("approach_") and metrics[key] < 0)
        ):
            raise ValueError("Invalid metric: " + key)
    if (metrics["approach_speed"] is None) != (metrics["approach_tilt"] is None):
        raise ValueError("Incomplete contact telemetry")
    if final["terminated"] and metrics["last_reward"] not in (-100, 100):
        raise ValueError("Invalid native terminal reward")
    score = landing_score(instance["family"], final["terminated"], metrics)
    if (
        metrics["score"] != final["return"]
        or metrics["landing_score"] != score
        or final["success"] != (score == 1)
        or metrics["win"] != int(score == 1)
    ):
        raise ValueError("Inconsistent landing result")
