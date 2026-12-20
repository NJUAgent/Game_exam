"""Check the shepherd's destination, flock size and losses."""

TARGETS = {
    "pasture": (2, 108, 3, 3, 1),
    "crossing": (45, 99, 4, 4, 1),
    "grove": (86, 91, 5, 4, 0),
    "valley": (74, 78, 6, 5, 1),
    "ridge": (135, 65, 7, 4, 0),
    "lowland": (188, 56, 7, 2, 0),
    "orchard": (152, 48, 8, 3, 2),
    "highland": (80, 38, 7, 3, 0),
    "summit": (105, 28, 8, 3, 0),
    "gateway": (197, 0, 8, 2, 1),
    "homeward": (122, 0, 8, 3, 0),
    "shepherd": (102, 0, 8, 6, 0),
}


def qualifies(state, family):
    _, y, found, followers, losses = TARGETS[family]
    arrived = state["player"][1] <= y if y else state["finish"]
    return (
        arrived
        and not state["failed"]
        and state["found"] >= found
        and state["following"] >= followers
        and state["lost"] <= losses
    )


def closed(state, family):
    return (
        state["failed"]
        or state["finish"]
        or state["lost"] > TARGETS[family][-1]
        or qualifies(state, family)
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    if (
        metrics["family"] != family
        or type(metrics["win"]) is not int
        or any(
            type(metrics[k]) is not int or not 0 <= metrics[k] <= 13
            for k in ("found", "following", "lost")
        )
        or any(type(metrics[k]) is not bool for k in ("finish", "failed"))
    ):
        raise ValueError("Invalid herd statistics: flock counts or finish flag")
    if (
        type(metrics["player"]) is not list
        or len(metrics["player"]) != 2
        or any(
            type(q) not in (int, float) or not 0 <= q < lim
            for q, lim in zip(metrics["player"], (60, 128))
        )
    ):
        raise ValueError("Invalid herd statistics: shepherd position")
    if metrics["following"] > metrics["found"] or metrics["following"] + metrics["lost"] > 13:
        raise ValueError("Invalid herd statistics")
    won = qualifies(metrics, family)
    if (
        metrics["win"] != int(won)
        or final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != closed(metrics, family)
    ):
        raise ValueError("Invalid herding result")
