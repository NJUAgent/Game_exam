"""Check whether the ball was sunk and compare strokes with par."""

from math import isfinite

# Carnival course index, par, stroke cap, cup rim.
EXAMS = {
    "bend": (1, 3, 6, [27, 1.5, -9]),
    "windmill": (2, 4, 7, [30, 0, 6]),
    "carousel": (3, 3, 6, [3.515, 0, -26.485]),
    "leap": (4, 3, 6, [0, 0, -24]),
    "pinball": (5, 4, 7, [0, 0, -25.456]),
    "cliff": (6, 4, 7, [-18, 3, -30]),
    "cove": (7, 3, 6, [11.196, 0, -25.392]),
    "slalom": (8, 4, 7, [-3, 0, -29.196]),
    "finale": (9, 5, 8, [30, 0, 18]),
}


def score(sunk, strokes, par):
    if not sunk:
        return 0.0
    return min(5, max(0, 4 + par - strokes)) / 5


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    index, par, cap, cup = EXAMS[family]
    if (
        metrics["family"] != family
        or metrics["course"] != index
        or metrics["par"] != par
        or metrics["cup"] != cup
        or metrics["stroke_limit"] != cap
    ):
        raise ValueError("Unexpected Mini Golf Mania course or objective")
    for key in ("course", "par", "stroke_limit", "frames", "strokes", "win"):
        if type(metrics[key]) is not int:
            raise ValueError("Expected integer counters")
    mode = metrics["mode"]
    sunk = mode == "in_hole"
    frames, strokes = metrics["frames"], metrics["strokes"]
    if mode not in ("moving", "aiming", "in_hole") or not 0 <= strokes <= cap:
        raise ValueError("Invalid ball mode or stroke count")
    if not 0 <= 15 * final["steps"] - frames <= (14 if sunk else 0):
        raise ValueError("Inconsistent simulation clock")
    if type(metrics["shots"]) is not list or len(metrics["shots"]) != strokes:
        raise ValueError("Missing stroke records")
    prev = -1
    for row in metrics["shots"]:
        if type(row) is not list or len(row) != 3 or not all(type(v) is int for v in row):
            raise ValueError("Invalid shot data")
        frame, angle, power = row
        if not prev < frame < frames or frame % 15 or not 0 <= angle < 360 or not 6 <= power <= 100:
            raise ValueError("Invalid launch time, angle or power")
        prev = frame
    if type(metrics["hazards"]) is not list:
        raise ValueError("Missing hazard ledger")
    prev = 0
    for row in metrics["hazards"]:
        if type(row) is not list or len(row) != 3:
            raise ValueError("Invalid hazard event")
        shot, frame, reason = row
        if (
            type(shot) is not int
            or type(frame) is not int
            or not 0 < shot <= strokes
            or not prev < frame <= frames
            or frame <= metrics["shots"][shot - 1][0]
            or (shot < strokes and frame > metrics["shots"][shot][0])
            or reason not in ("water", "cliff_fall")
        ):
            raise ValueError("Inconsistent hazard event")
        prev = frame
    if (
        type(metrics["ball"]) is not list
        or len(metrics["ball"]) != 3
        or any(type(x) not in (float, int) or not isfinite(x) for x in metrics["ball"])
    ):
        raise ValueError("Invalid ball position")
    if not strokes and mode != "aiming":
        raise ValueError("Ball left tee without a stroke")
    if sunk:
        event = {
            "holeNumber": index or 1,
            "totalStrokes": strokes,
            "par": par,
            "scoreRelative": strokes - par,
        }
        if (
            metrics["sink"] != event
            or any(type(v) is not int for v in metrics["sink"].values())
            or metrics["ball"] != [cup[0], cup[1] - 0.2, cup[2]]
        ):
            raise ValueError("Inconsistent native cup event or resting position")
    elif metrics["sink"] is not None:
        raise ValueError("Unexpected cup event")
    closed = sunk or (strokes == cap and mode == "aiming")
    expected = score(sunk, strokes, par)
    if (
        type(metrics["score"]) not in (int, float)
        or metrics["score"] != expected
        or metrics["win"] != int(expected == 1)
        or final["success"] != (expected == 1)
        or final["return"] != expected
        or final["terminated"] != closed
        or final["truncated"]
    ):
        raise ValueError("Inconsistent Mini Golf Mania result")
