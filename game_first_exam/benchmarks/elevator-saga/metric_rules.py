"""Grade transport progress and cross-check the upstream challenge outcome."""
import math

from instance_schema import CHALLENGES


def dispatch_score(family, transported, target, won, avg_wait_s):
    progress = min(transported, target) / target
    # Weight service quality by delivered progress, even before a native win.
    quality = min(1, max(0, (12 - avg_wait_s) / 5)) if family == "throughput" else 1
    score = progress * (90 + 10 * quality)
    return score if won else min(score, 99.999999)


def validate_metrics(final, instance):
    metrics = final["metrics"]
    _, _, _, target, limit_metric, limit = CHALLENGES[instance["family"]]
    for key in ("transported", "moves"):
        if type(metrics[key]) is not int or metrics[key] < 0:
            raise ValueError(f"invalid native counter: {key}")
    for key in ("simulated_seconds", "max_wait_s", "avg_wait_s"):
        if type(metrics[key]) not in (int, float) or not math.isfinite(metrics[key]) or metrics[key] < 0:
            raise ValueError(f"invalid native clock: {key}")

    transported, seconds = metrics["transported"], metrics["simulated_seconds"]
    rate = {"throughput": 1.7, "high-rise": 1.9, "wait-budget": 0.9, "dense-traffic": 1.1}
    # world.js starts elapsedSinceSpawn at 1.001 / spawnRate.
    if transported > math.floor(1.001 + seconds * rate[instance["family"]]):
        raise ValueError("more deliveries than spawned passengers")
    native_ended = transported >= target or metrics[limit_metric] >= limit
    native_won = transported >= target and metrics[limit_metric] <= limit
    if final["terminated"] != native_ended or final["success"] != native_won:
        raise ValueError("inconsistent native challenge outcome")
    if type(metrics["native_completion"]) is not int or metrics["native_completion"] != int(native_won):
        raise ValueError("inconsistent native completion flag")
    expected = dispatch_score(instance["family"], transported, target, native_won, metrics["avg_wait_s"])
    if type(metrics["dispatch_score"]) not in (int, float) or metrics["dispatch_score"] != expected:
        raise ValueError("inconsistent dispatch score")
    if final["return"] != transported or not 0 <= metrics["avg_wait_s"] <= metrics["max_wait_s"] <= seconds:
        raise ValueError("inconsistent transport or waiting statistics")

    # Only a native terminal step can advance fewer than 15 physics ticks.
    steps = final["steps"]
    lower = max(0, steps * 15 - (14 if native_ended else 0)) / 60
    if not lower - 1e-8 <= seconds <= steps / 4 + 1e-8:
        raise ValueError("native clock disagrees with the number of applied actions")
