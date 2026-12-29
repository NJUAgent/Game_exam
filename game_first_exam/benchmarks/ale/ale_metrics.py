"""Keep the native cumulative reward and verify the frozen target score."""
import math


def validate_metrics(final, instance, *, eligible=True):
    metrics = final["metrics"]
    if set(metrics) != {"native_return", "lives", "target_fraction", "normalized_score"}:
        raise ValueError("invalid ALE metric fields")
    native_return = metrics["native_return"]
    if (type(native_return) not in (int, float) or not math.isfinite(native_return)
            or native_return != final["return"] or (final["steps"] == 0 and native_return != 0)):
        raise ValueError("inconsistent ALE return")
    if type(metrics["lives"]) is not int or metrics["lives"] < 0:
        raise ValueError("invalid ALE lives")
    fraction = metrics["target_fraction"]
    target = instance["target"]
    expected_fraction = min(1.0, max(0.0, native_return / target)) if eligible else 0.0
    if type(fraction) not in (int, float) or fraction != expected_fraction:
        raise ValueError("inconsistent ALE target fraction")
    score = metrics["normalized_score"]
    if type(score) not in (int, float) or score != 100 * expected_fraction:
        raise ValueError("inconsistent ALE normalized score")
    if final["success"] != (eligible and native_return >= target):
        raise ValueError("inconsistent ALE success")
