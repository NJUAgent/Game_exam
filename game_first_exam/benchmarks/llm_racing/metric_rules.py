"""Only all-valid events have a championship time."""
import math


UNTIMED_STATUSES = ("NO ENTRY", "TIME UP", "DNF: CRASHED", "DNF: STALLED", "DNF: ECU FAILURE")


def _positive_time(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def timed(row):
    """Check the native lap and its public time together, including deleted finishes."""
    if not isinstance(row, dict) or not {"status", "lap", "lapTime"} <= row.keys():
        raise ValueError("incomplete native lap record")
    status, lap, seconds = row["status"], row["lap"], row["lapTime"]
    if status in UNTIMED_STATUSES and lap is None and seconds is None:
        return False
    if status != "FINISHED" or not isinstance(lap, dict) or not _positive_time(lap.get("time")):
        raise ValueError("inconsistent native lap")
    if lap.get("valid") is False and seconds is None:
        return False
    if lap.get("valid") is not True or not _positive_time(seconds) or lap["time"] != seconds:
        raise ValueError("inconsistent native lap time")
    return True


def score(rows):
    times = [r["lapTime"] for r in rows if timed(r)]
    return {"valid_track_count": len(times),
            "official_total_s": sum(times) if rows and len(times) == len(rows) else None}
