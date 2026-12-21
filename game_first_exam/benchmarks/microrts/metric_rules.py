"""Grade the native WinLoss reward."""
def validate_metrics(final, instance):
    metrics = final["metrics"]
    outcome = metrics.get("outcome")
    if (
        type(outcome) is not int or outcome not in {-1, 0, 1}
        or metrics != {"outcome": outcome, "success": int(final["success"])}
        or final["return"] != outcome or final["success"] != (outcome == 1)
        or (outcome != 0 and not final["terminated"])
    ):
        raise ValueError("inconsistent MicroRTS match outcome")
