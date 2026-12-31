"""Grade completed actions from the simulator's distance trace, in metres."""
from collections import deque
import math

from config_schema import mapping


STABLE_STEPS = 40
HOLD_STEPS = 100


def progress(distance, start, end):
    return min(1.0, max(0.0, (distance - start) / (end - start)))


def zone_progress(distances):
    """Yield the best stable run and total length of the current visit to [8, 10]."""
    window = deque(maxlen=STABLE_STEPS)
    stable = held = 0
    for step, distance in enumerate(distances, 1):
        if not 8 <= distance <= 10:
            window.clear()
            stable = held = 0
            continue
        held = min(held + 1, HOLD_STEPS)
        window.append(distance)
        # Longest suffix whose full range fits, including reversals within the window.
        while max(window) - min(window) > 0.5:
            window.popleft()
        stable = max(stable, len(window))
        yield step, stable, held


def score_stages(family, distances):
    """The caller removes the falling step. Reaching a milestone banks its credit."""
    peak = max(distances, default=0.0)
    if family == "start":
        return {"launch": 100 * progress(peak, 1, 5)}
    approach = progress(peak, 1, 8)
    if family == "precision-stop":
        best = max((stable for _, stable, _ in zone_progress(distances)), default=0)
        return {"approach": 30 * approach, "braking": 70 * best / STABLE_STEPS}
    if family != "stop-and-go":
        raise ValueError("unknown QWOP event")

    best_braking = best_hold = restart = 0.0
    for step, stable, held in zone_progress(distances):
        braking, hold = 20 * stable / STABLE_STEPS, 20 * held / HOLD_STEPS
        # Credit a single visit, never a combination of two separate visits.
        if braking + hold > best_braking + best_hold:
            best_braking, best_hold = braking, hold
        if stable == STABLE_STEPS and held == HOLD_STEPS:
            # Step numbers start at one. Only subsequent actions count for restart.
            restart = 40 * progress(max(distances[step:], default=0.0), 10, 30)
            break
    return {"approach": 20 * approach, "braking": best_braking, "hold": best_hold,
            "restart": restart}


def exam_metrics(family, distances, fell):
    stages = score_stages(family, distances[:-1] if fell else distances)
    return {"stage_scores": stages, "exam_score": sum(stages.values())}


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_metrics(final, instance):
    m = final["metrics"]
    mapping(m, {"native_return", "is_success", "time", "distance", "distances", "stage_scores", "exam_score"})
    if not all(finite(m[k]) for k in ("native_return", "distance", "time", "exam_score")):
        raise ValueError("invalid QWOP measurement")
    if (m["time"] < 0 or m["native_return"] != final["return"]
            or type(m["is_success"]) is not int or m["is_success"] != int(final["success"])
            or (final["success"] and not final["terminated"])):
        raise ValueError("inconsistent QWOP result")
    trace = m["distances"]
    if (not isinstance(trace, list) or len(trace) != final["steps"] or not all(map(finite, trace))
            or (trace and trace[-1] != m["distance"])):
        raise ValueError("inconsistent QWOP distance trace")
    expected = exam_metrics(instance["family"], trace, final["terminated"] and not final["success"])
    mapping(m["stage_scores"], set(expected["stage_scores"]))
    if (not all(map(finite, m["stage_scores"].values()))
            or any(m[key] != value for key, value in expected.items())):
        raise ValueError("QWOP stage scores disagree with the distance trace")
