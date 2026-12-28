"""Validate native delivery accounting and binary exam outcome."""
def validate_metrics(final, instance):
    metrics = final["metrics"]
    deliveries = metrics.get("deliveries")
    if type(deliveries) is not int or not 0 <= deliveries <= 2 * final["steps"]:
        raise ValueError("invalid delivery count")
    if (
        metrics != {"deliveries": deliveries, "native_return": final["return"],
                    "success": int(final["success"])}
        or final["success"] != (deliveries >= instance["target_deliveries"])
        or final["return"] != 20 * deliveries
    ):
        raise ValueError("inconsistent kitchen outcome")
