"""Cross-check native two-player win/loss returns against sealed live evidence."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if not isinstance(metrics, dict) or set(metrics) != {"win", "normalized_score", "native_returns"}:
        raise ValueError("invalid OpenSpiel metrics")
    returns = metrics["native_returns"]
    if (type(returns) is not list or len(returns) != 2
            or any(type(value) not in (int, float) or value not in (-1, 0, 1) for value in returns)
            or sum(returns) != 0):
        raise ValueError("invalid native returns")
    value = returns[instance["seat"]]
    if value != final["return"] or (not final["terminated"] and value != 0):
        raise ValueError("inconsistent native return")
    won = value == 1
    if (type(metrics["win"]) is not int or metrics["win"] != int(won) or final["success"] != won
            or type(metrics["normalized_score"]) is not int or metrics["normalized_score"] != 100 * won):
        raise ValueError("inconsistent OpenSpiel win")
