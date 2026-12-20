"""Score each match by outright victory and net deposits above the opening balance."""

import math

from instance_schema import OPENING, MAPS, PRIMARY, SCHEDULE, TARGETS, TIERS, TURNS


def credit(bank, target, rewards):
    victory = rewards[0] > max(rewards[1:])
    deposits = min(1.0, max(0.0, (bank - OPENING) / (target - OPENING)))
    return (20 * victory + 80 * deposits) / 100


def standings(matches):
    """Fixed denominators give zero credit to every unfinished fixture."""
    result = []
    for tier in TIERS:
        rows = [metrics for metrics in matches if metrics["tier"] == tier]
        result.append(
            {
                "tier": tier,
                "played": len(rows),
                "wins": sum(metrics["won"] for metrics in rows),
                "score": sum(metrics["score"] for metrics in rows) / len(MAPS),
            }
        )
    return result


def validate_metrics(final, instance):
    metrics = final["metrics"]
    games = metrics["matches"]
    complete = len(games) == len(TARGETS)
    if len(games) > len(TARGETS) or final["terminated"] != complete or final["truncated"]:
        raise ValueError("Unexpected league boundary")
    total = 0.0
    ticks = 0
    for i, game in enumerate(games):
        seed, players, tier, target = SCHEDULE[i]
        if (game["seed"], game["tier"], game["target"]) != (seed, tier, target):
            raise ValueError("Incorrect schedule")
        if len(game["banks"]) != players or len(game["status"]) != players:
            raise ValueError("Incorrect player count")
        if any(s not in ("ACTIVE", "DONE") for s in game["status"]) or game["status"][0] != "DONE":
            raise ValueError("Invalid match boundary")
        if type(game["tick"]) is not int or not 1 <= game["tick"] <= TURNS:
            raise ValueError("Invalid turn count")
        if any(type(b) not in (int, float) or not math.isfinite(b) or b < 0 for b in game["banks"]):
            raise ValueError("Invalid bank")
        rewards = game["rewards"]
        if len(rewards) != players or any(
            type(x) not in (int, float) or not math.isfinite(x) for x in rewards
        ):
            raise ValueError("Invalid native rewards")
        if game["won"] is not (rewards[0] > max(rewards[1:])):
            raise ValueError("Incorrect match winner")
        bank = game["banks"][0]
        if game["net"] != bank - OPENING or game["score"] != credit(bank, TARGETS[i], rewards):
            raise ValueError("Invalid deposit score")
        total += game["score"]
        ticks += game["tick"]
    if metrics["tiers"] != standings(games):
        raise ValueError("Inconsistent tier totals")
    partial = metrics["current_tick"]
    if type(partial) is not int or not 0 <= partial < TURNS or (complete and partial):
        raise ValueError("Invalid unfinished game")
    if ticks + partial != final["steps"]:
        raise ValueError("Invalid step accounting")
    score = total / len(TARGETS)
    if metrics[PRIMARY] != score or not math.isclose(final["return"], score, abs_tol=1e-12):
        raise ValueError("Inconsistent match aggregate")
    if final["success"] != (score == 1) or metrics["win"] != int(final["success"]):
        raise ValueError("Inconsistent full-credit flag")
