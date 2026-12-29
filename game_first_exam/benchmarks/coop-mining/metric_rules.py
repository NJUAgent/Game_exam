"""Verify the native extraction count and reference-normalized score."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if set(metrics) != {"native_return", "iron", "gold", "target_fraction", "normalized_score"}:
        raise ValueError("invalid Coop Mining metric fields")
    if any(type(v) not in (int, float) for v in metrics.values()):
        raise ValueError("expected numeric Coop Mining metrics")
    iron, gold = metrics["iron"], metrics["gold"]
    # A beam hits at most one deposit and can fire on steps 1, 4, 7, ...
    if (any(type(count) is not int or count < 0 for count in (iron, gold))
            or iron + gold > (final["steps"] + 2) // 3):
        raise ValueError("invalid native extraction counts")
    if final["terminated"] or final["truncated"]:
        if final["terminated"] and final["truncated"] or final["steps"] < 1000:
            raise ValueError("impossible native Coop Mining ending")
    score = iron + 8 * gold
    if metrics["native_return"] != score or final["return"] != score:
        raise ValueError("Coop Mining return disagrees with native extraction counts")
    target = instance["target"]
    fraction = min(1.0, score / target)
    if (metrics["target_fraction"] != fraction or metrics["normalized_score"] != 100 * fraction
            or final["success"] != (score >= target)):
        raise ValueError("Coop Mining return disagrees with the frozen score metric")
