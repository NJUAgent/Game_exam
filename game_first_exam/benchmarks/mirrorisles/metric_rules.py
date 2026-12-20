"""Require a player on every target and a target under every player."""


def outcome(m):
    return m["covered"] == m["players"] == m["targets"] and m["targets"] > 0, False


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if metrics["tick"] != final["steps"] or metrics["family"] != instance["family"]:
        raise ValueError("Episode identity or timing mismatch")
    won, lost = outcome(metrics)
    expected = "WIN" if won else "LOSS" if lost else "PLAY"
    if (
        metrics["status"] != expected
        or final["terminated"] != (won or lost)
        or final["truncated"]
        or metrics["win"] != int(won)
        or final["success"] != won
        or final["return"] != int(won)
    ):
        raise ValueError("Native outcome and reported score disagree")
