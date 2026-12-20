"""Check the final flight readings against the mission's target ranges."""

import math

from events import MISSIONS

OUTCOMES = {
    "flying",
    "mission_complete",
    "orbit_achieved",
    "target_reached",
    "escaped",
    "crash",
    "fuel_exhausted",
    "suborbital",
    "aborted",
}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    mission, checks = MISSIONS[instance["family"]]
    telemetry = metrics["telemetry"]
    if (
        metrics["family"] != instance["family"]
        or telemetry["mission"] != mission
        or metrics["tick"] != final["steps"]
        or telemetry["outcome"] not in OUTCOMES
        or not 1 <= telemetry["stage"] <= telemetry["stages"]
    ):
        raise ValueError("Flight mismatch")
    numbers = [
        metrics["peak"],
        telemetry["seconds"],
        telemetry["speed"],
        telemetry["mass"],
        telemetry["fuel"],
        telemetry["altitude"],
        telemetry["cost"],
        telemetry["budget"],
    ]
    numbers.extend(telemetry[k] for k in ("periapsis", "apoapsis") if telemetry[k] is not None)
    if any(type(x) not in (float, int) or not math.isfinite(x) for x in numbers):
        raise ValueError("Invalid telemetry")
    if (
        metrics["peak"] < max(0, telemetry["altitude"])
        or telemetry["fuel"] < 0
        or telemetry["cost"] > telemetry["budget"]
        or telemetry["mass"] <= 0
        or telemetry["speed"] < 0
        or not 0 <= telemetry["seconds"] <= final["steps"] * 801
    ):
        raise ValueError("Impossible flight")
    ended = telemetry["outcome"] != "flying"
    if final["terminated"] != ended or final["truncated"] or (ended and final["steps"] == 0):
        raise ValueError("Native termination mismatch")
    score = 0.1 if checks and metrics["peak"] >= 100_000 else 0.0
    if telemetry["outcome"] == "mission_complete":
        if metrics["peak"] < 100_000:
            raise ValueError("Mission success below the launch milestone")
        misses = 0
        for key, (minimum, maximum) in checks.items():
            if (
                telemetry[key] is None
                or telemetry[key] < minimum
                or (maximum is not None and telemetry[key] > maximum)
            ):
                misses += 1
        score = (1.0, 0.6, 0.3)[misses]
    if (
        metrics["flight_score"] != score
        or final["success"] != (score == 1)
        or metrics["win"] != int(score == 1)
        or not math.isclose(final["return"], score, abs_tol=1e-12, rel_tol=0)
    ):
        raise ValueError("Invalid flight score")
