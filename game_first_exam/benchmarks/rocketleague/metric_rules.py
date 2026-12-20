"""Check kickoff results and include unfinished kickoffs in the goal share denominator."""


def validate_metrics(final, instance):
    step_limit, boost_limit = {
        "open": (64, 64),
        "standard": (52, 24),
        "limited-boost": (44, 20),
        "sprint": (38, 16),
    }[instance["family"]]
    metrics = final["metrics"]
    history = metrics["periods"]
    if not isinstance(history, list) or len(history) > 3:
        raise ValueError("Invalid number of kickoffs")
    steps, boosts = metrics["current_steps"], metrics["current_boosts"]
    if (
        type(steps) is not int
        or type(boosts) is not int
        or not 0 <= steps < step_limit
        or not 0 <= boosts <= min(steps, boost_limit)
        or (len(history) == 3 and steps)
    ):
        raise ValueError("Invalid ongoing period")
    goals_for = goals_against = 0
    for i, row in enumerate(history):
        pair = row["goals_for"], row["goals_against"]
        period_steps, period_boosts = row["steps"], row["boosts"]
        if (
            any(type(x) is not int for x in (*pair, period_steps, period_boosts))
            or row["seed"] != 42 + i
        ):
            raise ValueError("Invalid period evidence")
        if (
            pair not in ((0, 0), (1, 0), (0, 1))
            or (pair == (0, 0) and period_steps != step_limit)
            or not 1 <= period_steps <= step_limit
            or not 0 <= period_boosts <= min(boost_limit, period_steps)
        ):
            raise ValueError("Invalid period result")
        goals_for += pair[0]
        goals_against += pair[1]
        steps += period_steps
    remaining = 3 - len(history)
    won = remaining == 0 and goals_for > goals_against
    if (
        steps != final["steps"]
        or (metrics["goals_for"], metrics["goals_against"]) != (goals_for, goals_against)
        or metrics["goal_share"] != goals_for / max(1, goals_for + goals_against + remaining)
    ):
        raise ValueError("Scoreboard disagrees with kickoff history")
    if (
        final["terminated"] != (remaining == 0)
        or final["success"] != won
        or metrics["success"] != int(won)
        or final["return"] != goals_for - goals_against
    ):
        raise ValueError("Match verdict disagrees with scoreboard")
