"""Validate the two native escape goals against the sealed fish flags."""


def validate_metrics(final, instance):
    m = final["metrics"]
    if m["family"] != instance["family"] or type(m["tick"]) is not int or m["tick"] != final["steps"]:
        raise ValueError("Unexpected room or decision count")
    fish = [m["small"], m["big"]]
    for flags in fish:
        if (len(flags) != 2 or any(type(x) is not int or x not in (0, 1) for x in flags)
                or flags == [1, 0]):
            raise ValueError("Invalid native escape flags")
    score = sum(out for out, alive in fish) / 2
    win = score == 1
    alive = all(alive for out, alive in fish)
    if (m["win"] != int(win) or m["solvable"] != int(alive) or final["success"] != win
            or final["terminated"] != (win or not alive) or final["truncated"]
            or m["fraction_escaped"] != score or final["return"] != score):
        raise ValueError("Invalid fish escape claim")
