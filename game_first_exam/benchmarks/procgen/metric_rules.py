"""Validate native Procgen reward and end markers."""
import math


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if set(metrics) != {"native_return", "level_complete", "native_episode_ended"}:
        raise ValueError("Unexpected Procgen metrics")
    score = metrics["native_return"]
    if type(score) not in (int, float) or not math.isfinite(score) or score != final["return"]:
        raise ValueError("Procgen native return mismatch")
    if metrics["native_episode_ended"] is not final["terminated"] or final["truncated"]:
        raise ValueError("Procgen native boundary mismatch")
    if metrics["level_complete"] is not final["success"] or (final["success"] and not final["terminated"]):
        raise ValueError("Procgen completion mismatch")
    if final["steps"] == 0 and score != 0:
        raise ValueError("Procgen reward without execution")
