"""Check detector probabilities and count boards that meet all optical constraints."""

import math

DETECTORS = {
    "primer": [1, 1, 1, 1],
    "branch": [2, 2, 3, 3],
    "phases": [1, 1, 2, 2],
    "cascade": [2, 3, 3, 2],
    "routing": [2, 4, 3, 3],
    "precision": [3, 4, 3, 3],
    "resonance": [4, 3, 3, 2],
    "coupled": [2, 4, 3, 3],
}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    required = DETECTORS[instance["family"]]
    solved = metrics["cleared"]
    if (
        metrics["family"] != instance["family"]
        or metrics["tick"] != final["steps"]
        or len(solved) > len(required)
    ):
        raise ValueError("Scenario or tick mismatch")
    previous = 0
    for row, count in zip(solved, required):
        values = row["detected"]
        if (
            len(values) != count
            or any(type(p) not in (int, float) or not math.isfinite(p) or p <= 0.01 for p in values)
            or not 0.99 < sum(values) <= 1.00000001
            or not 0 <= row["forbidden"] < 0.01
            or sum(values) + row["forbidden"] > 1.00000001
        ):
            raise ValueError("Optical objectives not met")
        if type(row["step"]) is not int or not previous < row["step"] <= final["steps"]:
            raise ValueError("Invalid completion order")
        previous = row["step"]
    score = len(solved) / len(required)
    if metrics["fraction_cleared"] != score or final["return"] != score:
        raise ValueError("Invalid partial credit")
    win = len(solved) == len(required)
    if (
        metrics["win"] != int(win)
        or final["success"] != win
        or final["terminated"]
        or (final["reason"] == "policy_stop") != win
        or final["truncated"]
        or (win and previous != final["steps"])
    ):
        raise ValueError("Invalid completion claim")
