"""Score final approach and check the native end flags."""

import math

from instance_schema import COURSE_RADIUS, NATIVE_LIMIT, START_DISTANCE, TARGET_RADIUS


def sailing_score(family, distance):
    if distance < TARGET_RADIUS:
        return 100.0
    start = START_DISTANCE[family]
    return min(99.999999, round(100 * max(0.0, start - distance) / (start - TARGET_RADIUS), 6))


def validate_metrics(final, instance):
    metrics = final["metrics"]
    distance = metrics["distance_m"]
    if type(distance) not in (int, float) or not math.isfinite(distance) or distance < 0:
        raise ValueError("invalid sailing distance")
    terminated = distance < TARGET_RADIUS or distance >= COURSE_RADIUS
    won = distance < TARGET_RADIUS
    truncated = final["steps"] == NATIVE_LIMIT
    if final["terminated"] != terminated or final["truncated"] != truncated or final["steps"] > NATIVE_LIMIT:
        raise ValueError("inconsistent native sailing flags")
    if won:
        expected = "target_reached"
    elif terminated:
        expected = "course_exit"
    elif truncated:
        expected = "native_time_limit"
    else:
        expected = "sailing"
    if (metrics["outcome"] != expected or final["success"] != won
            or type(metrics["success"]) is not int or metrics["success"] != int(won)):
        raise ValueError("inconsistent sailing outcome")
    family = instance["family"]
    start = START_DISTANCE[family]
    score = metrics["sailing_score"]
    if final["steps"] == 0 and not math.isclose(distance, start, rel_tol=0, abs_tol=1e-9):
        raise ValueError("sailing distance changed without a step")
    if type(score) not in (int, float) or score != sailing_score(family, distance):
        raise ValueError("inconsistent sailing score")
    # The upstream shaping term telescopes in L8, not the Euclidean scoring distance.
    for norm, radius in ((metrics["start_l8"], start), (metrics["final_l8"], distance)):
        if type(norm) not in (int, float) or not radius / 2**0.375 - 1e-9 <= norm <= radius + 1e-9:
            raise ValueError("invalid sailing distance norm")
    expected_return = 10 * (metrics["start_l8"] - metrics["final_l8"]) - 0.1 * (final["steps"] - terminated)
    if terminated:
        expected_return += 100 if won else -100
    if not math.isclose(final["return"], expected_return, rel_tol=0, abs_tol=1e-7):
        raise ValueError("inconsistent native sailing return")
