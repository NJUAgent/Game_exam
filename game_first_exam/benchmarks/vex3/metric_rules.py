"""Validate ordered in-game milestones and incremental returns."""
import math

from instance_schema import POINTS, reached


def validate_metrics(final, instance):
    m = final["metrics"]
    act = instance["level"]
    events = m["milestones"]
    if type(m["level"]) is not int or m["level"] != act or not isinstance(events, list):
        raise ValueError("wrong act or milestone record")
    if len(events) > len(POINTS[act]):
        raise ValueError("extra milestone")
    if type(m["deaths"]) is not int or m["deaths"] < 0:
        raise ValueError("invalid deaths")
    limit = 4 if act == 1 else 6
    if type(m["checkpoints_passed"]) is not int or not 0 <= m["checkpoints_passed"] <= limit:
        raise ValueError("invalid checkpoint count")
    previous = 0
    for i, event in enumerate(events):
        tick = event["tick"]
        if type(tick) is not int or not previous < tick <= final["steps"] * 4:
            raise ValueError("invalid or duplicate milestone time")
        previous = tick
        if type(event["checkpoints"]) is not int or not 0 <= event["checkpoints"] <= limit:
            raise ValueError("invalid checkpoint evidence")
        if event["flag"] is not None and (type(event["flag"]) is not int or not 0 <= event["flag"] < limit):
            raise ValueError("invalid flag")
        if type(event["exit"]) is not bool or type(event["deaths"]) is not int:
            raise ValueError("invalid native outcome")
        if act in (3, 4, 5) and any(type(event[k]) not in (int, float) or not math.isfinite(event[k])
                                    for k in ("x", "y", "vy")):
            raise ValueError("invalid player position")
        if not reached(act, i, event):
            raise ValueError("milestone disagrees with native state")
    score = sum(POINTS[act][:len(events)]) / 100
    won = len(events) == len(POINTS[act])
    if type(m["native_terminal"]) is not bool or final["terminated"] != bool(won or m["deaths"] or m["native_terminal"]):
        raise ValueError("inconsistent terminal event")
    if won and (m["deaths"] or (act == 1 and not m["native_terminal"])):
        raise ValueError("invalid completion")
    if m["success"] != int(won) or final["success"] != won:
        raise ValueError("success disagrees with milestones")
    if m["progress"] != score or not math.isclose(final["return"], score, abs_tol=1e-10):
        raise ValueError("return disagrees with milestone points")
