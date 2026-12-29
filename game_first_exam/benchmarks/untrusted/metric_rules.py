"""Recompute progress from sealed native milestones, without prescribing an exit route."""
from instance_schema import ADVANCED


def puzzle_score(first, second, exited):
    return 100 if exited else 33 * first + 34 * second


def advanced_score(family, progress, exited):
    return 100 if exited else 25 * progress


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    locked, exited, dead, failed = (metrics[k] for k in ("edit_locked", "native_exit", "native_death", "edit_failed"))
    if (any(type(v) is not bool for v in (locked, exited, dead, failed))
            or type(metrics["commands"]) is not int or metrics["commands"] != final["steps"]
            or (locked and final["steps"] == 0) or ((failed or exited or dead) and not locked)
            or (exited and (dead or failed)) or final["success"] != exited
            or final["terminated"] != (exited or dead or failed) or final["truncated"]):
        raise ValueError("inconsistent Untrusted execution")
    if family in ADVANCED:
        progress = metrics["progress"]
        if type(progress) is not int or not 0 <= progress <= 3:
            raise ValueError("invalid Untrusted milestone")
        score = advanced_score(family, progress, exited)
    else:
        first, second = metrics["first_milestone"], metrics["second_milestone"]
        if not all(type(v) is bool for v in (first, second)):
            raise ValueError("invalid Untrusted milestone flags")
        score = puzzle_score(first, second, exited)
    if failed:
        score = 0
    if (type(metrics["puzzle_score"]) is not int or metrics["puzzle_score"] != score
            or (score and not locked) or final["return"] != score):
        raise ValueError("inconsistent Untrusted score")
