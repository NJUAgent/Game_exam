"""Award points for milestones reached in order, including those reached before a death."""

import math

from instance_schema import POINTS, reached


def validate_metrics(final, instance):
    metrics = final["metrics"]
    act = instance["level"]
    events = metrics["milestones"]
    if type(metrics["level"]) is not int or metrics["level"] != act or not isinstance(events, list):
        raise ValueError("wrong act or milestone record")
    if len(events) > len(POINTS[act]):
        raise ValueError("extra milestone")
    if type(metrics["deaths"]) is not int or metrics["deaths"] < 0:
        raise ValueError("invalid deaths")
    checkpoint_limit = 4 if act == 1 else 6
    if (
        type(metrics["checkpoints_passed"]) is not int
        or not 0 <= metrics["checkpoints_passed"] <= checkpoint_limit
    ):
        raise ValueError("invalid checkpoint count")
    previous_tick = 0
    for i, event in enumerate(events):
        tick = event["tick"]
        if type(tick) is not int or not previous_tick < tick <= final["steps"] * 4:
            raise ValueError("invalid or duplicate milestone time")
        previous_tick = tick
        if (
            type(event["checkpoints"]) is not int
            or not 0 <= event["checkpoints"] <= checkpoint_limit
        ):
            raise ValueError("invalid checkpoint evidence")
        if event["flag"] is not None and (
            type(event["flag"]) is not int or not 0 <= event["flag"] < checkpoint_limit
        ):
            raise ValueError("invalid flag")
        if type(event["exit"]) is not bool or type(event["deaths"]) is not int:
            raise ValueError("invalid native outcome")
        if act in (3, 4, 5) and any(
            type(event[k]) not in (int, float) or not math.isfinite(event[k])
            for k in ("x", "y", "vy")
        ):
            raise ValueError("invalid player position")
        if not reached(act, i, event):
            raise ValueError("milestone disagrees with native state")
    score = sum(POINTS[act][: len(events)]) / 100
    won = len(events) == len(POINTS[act])
    native_stop = metrics["native_terminal"]
    policy_stop = (won or metrics["deaths"] > 0) and not native_stop
    if type(native_stop) is not bool or final["terminated"] != native_stop:
        raise ValueError("inconsistent native terminal event")
    if (final["reason"] == "policy_stop") != policy_stop:
        raise ValueError("inconsistent evaluation stop")
    if won and (metrics["deaths"] or (act == 1 and not metrics["native_terminal"])):
        raise ValueError("invalid completion")
    if metrics["success"] != int(won) or final["success"] != won:
        raise ValueError("success disagrees with milestones")
    if metrics["progress"] != score or not math.isclose(final["return"], score, abs_tol=1e-10):
        raise ValueError("return disagrees with milestone points")
