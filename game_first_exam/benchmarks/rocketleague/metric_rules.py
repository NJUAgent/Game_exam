"""Validate each native goal counter, then recompute the match score."""


def validate_metrics(final, instance):
    limit, budget = {"open": (64, 64), "standard": (52, 24), "limited-boost": (44, 20),
                     "sprint": (38, 16)}[instance["family"]]
    metrics = final["metrics"]
    history = metrics["periods"]
    if not isinstance(history, list) or len(history) > 3:
        raise ValueError("Invalid number of kickoffs")
    steps, boosts = metrics["current_steps"], metrics["current_boosts"]
    if (type(steps) is not int or type(boosts) is not int or not 0 <= steps < limit
            or not 0 <= boosts <= min(steps, budget) or (len(history) == 3 and steps)):
        raise ValueError("Invalid ongoing period")
    own = against = 0
    for i, row in enumerate(history):
        pair = row["goals_for"], row["goals_against"]
        used, consumed = row["steps"], row["boosts"]
        if any(type(x) is not int for x in (*pair, used, consumed)) or row["seed"] != 42 + i:
            raise ValueError("Invalid period evidence")
        if (pair not in ((0, 0), (1, 0), (0, 1)) or (pair == (0, 0) and used != limit)
                or not 1 <= used <= limit or not 0 <= consumed <= min(budget, used)):
            raise ValueError("Invalid period result")
        own += pair[0]
        against += pair[1]
        steps += used
    remaining = 3 - len(history)
    won = remaining == 0 and own > against
    if (steps != final["steps"] or (metrics["goals_for"], metrics["goals_against"]) != (own, against)
            or metrics["goal_share"] != own / max(1, own + against + remaining)):
        raise ValueError("Scoreboard disagrees with kickoff history")
    if (final["terminated"] != (remaining == 0) or final["success"] != won
            or metrics["success"] != int(won) or final["return"] != own - against):
        raise ValueError("Match verdict disagrees with scoreboard")
