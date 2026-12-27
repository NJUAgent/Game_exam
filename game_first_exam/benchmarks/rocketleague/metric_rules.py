"""Recompute one continuous match from native scoreboard changes."""


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if type(metrics["seed"]) is not int or metrics["seed"] != instance["seed"]:
        raise ValueError("Unexpected match seed")
    # GameWorld's pinned single-player page has no terminal whistle.
    if metrics["native_terminal"] is not False or final["terminated"] or final["reason"] == "policy_stop":
        raise ValueError("Unexpected early match termination")
    goals = metrics["goals"]
    if not isinstance(goals, list):
        raise ValueError("Expected a list of score changes")
    own = against = previous_step = 0
    for goal in goals:
        step, new_own, new_against = goal["step"], goal["goals_for"], goal["goals_against"]
        if any(type(v) is not int for v in (step, new_own, new_against)):
            raise ValueError("Invalid score event")
        if not previous_step < step <= final["steps"]:
            raise ValueError("Score event outside the match")
        if (new_own - own, new_against - against) not in ((1, 0), (0, 1)):
            raise ValueError("Each event must add exactly one goal")
        own, against, previous_step = new_own, new_against, step
    if any(type(metrics[k]) is not int for k in ("goals_for", "goals_against", "success")):
        raise ValueError("Invalid final scoreboard")
    if (metrics["goals_for"], metrics["goals_against"]) != (own, against):
        raise ValueError("Scoreboard disagrees with the sequence of goals")
    complete = final["steps"] == instance["max_steps"]
    if (final["reason"] == "step_limit") != complete:
        raise ValueError("Inconsistent match duration")
    won = complete and own > against
    share = own / max(1, own + against) if complete else 0.0
    if type(metrics["goal_share"]) is not float or metrics["goal_share"] != share:
        raise ValueError("Incorrect goal share")
    if final["success"] != won or metrics["success"] != int(won) or final["return"] != own - against:
        raise ValueError("Result disagrees with the final score")
