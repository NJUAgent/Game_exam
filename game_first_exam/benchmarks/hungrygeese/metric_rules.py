"""Count outright wins across the full schedule, including unplayed matches in the denominator."""

import math

from instance_schema import LINEUPS, PRIMARY, SCHEDULE, SEED, TURNS


def outright(scores, status):
    return all(s == "DONE" for s in status) and scores[0] > max(scores[1:])


def validate_metrics(final, instance):
    metrics = final["metrics"]
    games = metrics["matches"]
    complete = len(games) == len(SCHEDULE)
    if len(games) > len(SCHEDULE) or final["terminated"] != complete or final["truncated"]:
        raise ValueError("Unexpected league boundary")
    wins = ticks = 0
    for i, game in enumerate(games):
        if game["seed"] != SEED + i or game["tier"] != SCHEDULE[i]:
            raise ValueError("Incorrect schedule")
        if game["opponents"] != list(LINEUPS[game["tier"]]):
            raise ValueError("Incorrect opponent lineup")
        scores, status = game["scores"], game["status"]
        if len(scores) != 4 or len(status) != 4:
            raise ValueError("Invalid player count")
        if any(s not in ("ACTIVE", "DONE") for s in status) or status[0] != "DONE":
            raise ValueError("Invalid match boundary")
        if type(game["tick"]) is not int or not 1 <= game["tick"] <= TURNS:
            raise ValueError("Invalid turn count")
        if any(type(s) not in (int, float) or not math.isfinite(s) for s in scores):
            raise ValueError("Invalid native scores")
        won = outright(scores, status)
        if game["won"] is not won:
            raise ValueError("Result disagrees with native rank")
        wins += int(won)
        ticks += game["tick"]
    partial = metrics["current_tick"]
    if type(partial) is not int or not 0 <= partial < TURNS or (complete and partial):
        raise ValueError("Invalid unfinished game")
    if ticks + partial != final["steps"] or metrics["wins"] != wins:
        raise ValueError("Inconsistent totals")
    score = wins / len(SCHEDULE)
    if metrics[PRIMARY] != score or not math.isclose(final["return"], score, abs_tol=1e-12):
        raise ValueError("Inconsistent win rate")
    if final["success"] != (score == 1) or metrics["win"] != int(final["success"]):
        raise ValueError("Inconsistent full-credit flag")
