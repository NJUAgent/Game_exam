"""Verify native points and the native referee's independent verdict."""
from config_schema import mapping
from instance_schema import MONTHS


def validate_metrics(final, instance):
    metrics = final["metrics"]
    mapping(metrics, {"native_score", "months_completed", "referee_verdict"}, label="Selenia City metrics")
    score, months, verdict = metrics["native_score"], metrics["months_completed"], metrics["referee_verdict"]
    if type(score) is not int or score < 0 or score != final["return"]:
        raise ValueError("Selenia City points disagree")
    if type(months) is not int or not 0 <= months <= min(final["steps"], MONTHS):
        raise ValueError("inconsistent number of completed lunar months")
    if final["terminated"]:
        if type(verdict) is not int or verdict != int(months == MONTHS and score > 0):
            raise ValueError("inconsistent native verdict")
    elif verdict is not None or months != final["steps"] or months >= MONTHS:
        raise ValueError("unfinished Selenia City run has a native verdict")
    if final["success"] != (verdict == 1):
        raise ValueError("Selenia City success disagrees with the native verdict")
