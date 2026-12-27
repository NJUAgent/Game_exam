"""Check each depth change and calculate progress toward the surface."""

import math

TARGETS = {"escape": 0}


def progress(changes):
    return (9 - min((row[2] for row in changes), default=9)) / 9


def validate_metrics(final, instance):
    metrics = final["metrics"]
    target = TARGETS[instance["family"]]
    steps = final["steps"]
    if (
        metrics["family"] != instance["family"]
        or type(metrics["tick"]) is not int
        or metrics["tick"] != steps
        or not isinstance(metrics["changes"], list)
    ):
        raise ValueError("Wrong scenario or turn count")

    previous, depth = 0, 9
    for step, event, after in metrics["changes"]:
        if (
            type(step) is not int
            or not previous < step <= steps
            or type(after) is not int
            or depth == target
        ):
            raise ValueError("Invalid order of depth changes")
        if event == "exit":
            # Every board starts eight columns away from its exit.
            if step - previous < 8 or after != depth - 1:
                raise ValueError("Unreachable or skipped exit")
        elif event == "caught":
            if depth == 9 or after != depth + 1:
                raise ValueError("Invalid throwback")
        else:
            raise ValueError("Unknown change of depth")
        previous, depth = step, after

    score = progress(metrics["changes"])
    win = depth == target
    if (
        type(metrics["depth"]) is not int
        or metrics["depth"] != depth
        or metrics["escaped"] is not (depth == 0)
        or type(metrics["win"]) is not int
        or metrics["win"] != int(win)
    ):
        raise ValueError("Outcome disagrees with depth changes: depth or escape result")
    if (
        final["success"] != win
        or metrics["score"] != score
        or not math.isclose(final["return"], score, abs_tol=1e-10)
    ):
        raise ValueError("Outcome disagrees with depth changes: progress score")
    if final["terminated"] != win or final["truncated"] or (win and previous != steps):
        raise ValueError("Outcome disagrees with depth changes")
