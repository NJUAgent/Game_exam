"""Check native penalty arithmetic and distinguish controller failure from engine faults."""
import re

from instance_schema import ASSIGNMENTS, dispatch_score, target_met

NATIVE_FIELDS = {"flights", "handled", "unfinished", "collisions", "delaySec", "extraFuel", "fuel",
                 "errors", "delayPts", "fuelPts", "collisionPts", "unfinishedPts", "score", "time"}


def validate_metrics(final, instance):
    metrics = final["metrics"]
    status, result, digest = (metrics[k] for k in ("controller_status", "native_result", "controller_sha256"))
    submitted = final["steps"] == 1
    if status not in ({"invalid_source", "invalid_controller", "controller_timeout", "native_result"}
                      if submitted else {"not_submitted"}):
        raise ValueError("controller status disagrees with the submission budget")
    if status in {"not_submitted", "invalid_source"}:
        if digest is not None:
            raise ValueError("unexpected controller digest")
    elif not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("invalid controller digest")

    if status == "native_result":
        if not isinstance(result, dict) or set(result) != NATIVE_FIELDS or any(type(v) is not int or v < 0 for v in result.values()):
            raise ValueError("invalid native result")
        _, _, arrivals, departures, last = ASSIGNMENTS[instance["family"]]
        if (result["flights"] != arrivals + departures
                or result["handled"] + result["unfinished"] != result["flights"]
                or result["delayPts"] != result["delaySec"]
                or abs(2 * result["fuelPts"] - result["extraFuel"]) > 1
                or result["extraFuel"] > result["fuel"]
                or result["collisionPts"] != 1000 * result["collisions"]
                or result["unfinishedPts"] != 2000 * result["unfinished"]
                or result["score"] != sum(result[k] for k in ("delayPts", "fuelPts", "collisionPts", "unfinishedPts"))
                or not last < result["time"] <= last + 1200
                or (result["unfinished"] > 0 and result["time"] != last + 1200)
                or final["return"] != -result["score"]
                or final["truncated"] != (result["unfinished"] > 0)
                or final["terminated"] != (result["unfinished"] == 0)):
            raise ValueError("inconsistent native penalty or ending")
    elif result is not None or final["terminated"] or final["truncated"] or final["return"] != 0:
        raise ValueError("unexpected native result")
    won = target_met(status, result, instance["penalty_limit"])
    score = metrics.get("dispatch_score")
    if type(score) not in (int, float) or score != dispatch_score(status, result, instance["penalty_limit"]):
        raise ValueError("inconsistent dispatch score")
    if final["success"] != won or type(metrics["target_met"]) is not int or metrics["target_met"] != int(won):
        raise ValueError("inconsistent Holding Pattern score")
