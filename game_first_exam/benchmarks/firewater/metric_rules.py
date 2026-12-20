"""Check that both characters reached their exits in the assigned forest level."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if type(metrics["level"]) is not int or metrics["level"] != instance["level"]:
        raise ValueError("unexpected forest level")
    for role in ("fireboy", "watergirl"):
        if type(metrics[role]) is not int or metrics[role] < 0:
            raise ValueError(f"invalid diamond count for {role}")

    terminal_event = (metrics["terminal_outcome"], metrics["terminal_reason"])
    valid_events = {
        (None, None),
        ("success", "level_completed"),
        ("fail", "level_failed"),
        ("fail", "level_ended"),
    }
    won = terminal_event == ("success", "level_completed")
    if terminal_event not in valid_events or final["terminated"] != (
        won or terminal_event != (None, None)
    ):
        raise ValueError("inconsistent native terminal event")
    if final["success"] != won or final["return"] != float(won) or metrics["success"] != int(won):
        raise ValueError("reward disagrees with native level completion")
