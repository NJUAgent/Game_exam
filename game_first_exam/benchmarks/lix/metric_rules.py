"""Lix rescue progress and validation of trusted native counters."""

from math import isclose, isfinite


def rescue_score(saved, required):
    return 100.0 * min(saved, required) / required


def validate_metrics(final, instance):
    metrics = final["metrics"]
    counters = {"success", "saved", "in_hatch", "out", "skills_used", "tick"}
    if set(metrics) != counters | {"rescue_score"}:
        raise ValueError("unexpected Lix metric fields")
    if any(type(metrics[key]) is not int or metrics[key] < 0 for key in counters):
        raise ValueError("invalid Lix counters")
    saved, in_hatch, out = (metrics[key] for key in ("saved", "in_hatch", "out"))
    steps = final["steps"]
    solved = saved >= instance["required"]
    if (saved + in_hatch + out > instance["initial"] or final["return"] != saved
            or metrics["skills_used"] > steps or not 45 <= metrics["tick"] <= 45 + 15 * steps
            or metrics["success"] != int(solved) or final["success"] != solved
            or final["terminated"] != (solved or in_hatch + out == 0)):
        raise ValueError("inconsistent Lix native outcome")
    # At most one new lix per native spawn interval, starting at tick 45.
    interval = {"gap-crossing": 96, "switchback": 15, "split-rescue": 44}[instance["family"]]
    if instance["initial"] - in_hatch > 1 + (metrics["tick"] - 45) // interval:
        raise ValueError("rescue count exceeds native release schedule")
    score = metrics["rescue_score"]
    if (type(score) not in (int, float) or not isfinite(score) or not 0 <= score <= 100
            or not isclose(score, rescue_score(saved, instance["required"]), abs_tol=1e-12)):
        raise ValueError("inconsistent Lix rescue score")
