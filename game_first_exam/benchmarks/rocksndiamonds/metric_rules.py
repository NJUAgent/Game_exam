"""Check the recorded level result against the game's win status."""

from instance_schema import level_number


def validate_metrics(final, instance):
    metrics = final["metrics"]
    level = level_number(instance["family"])
    if (
        metrics["level"] != level
        or metrics["tick"] != final["steps"]
        or metrics["status"] not in ("PLAY", "WIN", "LOSS")
    ):
        raise ValueError("Unexpected level, tick or outcome")
    win = metrics["status"] == "WIN"
    if final["terminated"] != (metrics["status"] != "PLAY") or final["truncated"]:
        raise ValueError("Unexpected terminal state")
    if final["success"] != win or metrics["win"] != int(win) or final["return"] != int(win):
        raise ValueError("Result disagrees with native outcome")
