"""Award half the score for each fish that escaped, even if the other fish died."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if (
        metrics["family"] != instance["family"]
        or type(metrics["tick"]) is not int
        or metrics["tick"] != final["steps"]
    ):
        raise ValueError("Unexpected room or decision count")
    fish = [metrics["small"], metrics["big"]]
    for flags in fish:
        if (
            len(flags) != 2
            or any(type(x) is not int or x not in (0, 1) for x in flags)
            or flags == [1, 0]
        ):
            raise ValueError("Invalid native escape flags")
    score = sum(out for out, alive in fish) / 2
    win = score == 1
    alive = all(alive for out, alive in fish)
    if (
        metrics["win"] != int(win)
        or metrics["solvable"] != int(alive)
        or final["success"] != win
        or final["terminated"] != (win or not alive)
        or final["truncated"]
        or metrics["fraction_escaped"] != score
        or final["return"] != score
    ):
        raise ValueError("Invalid fish escape claim")
