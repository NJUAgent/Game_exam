"""Shared clock, verdict and two-seat scoring checks."""
import math


def validate_clock(clock, count):
    if (not isinstance(clock.get("trial"), str) or not clock["trial"]
            or type(count) is not int or count < 0
            or any(type(clock.get(k)) not in (float, int) or not math.isfinite(clock[k])
                   for k in ("started", "ended"))
            or not 0 < clock["started"] <= clock["ended"]):
        raise ValueError("invalid session evidence")


def schedule(names, seeds):
    if len(names) != 2 or len(set(names)) != 2:
        raise ValueError("exactly two distinct entrants required")
    return [dict(id=2*i+j, seed=seed, players=seats)
            for i, seed in enumerate(seeds) for j, seats in enumerate((list(names), list(reversed(names))))]


def validate_result(game):
    seats = ("PLR1", "PLR2")
    regions, armies, faults = game["regions"], game["armies"], game["faults"]
    if (len(regions) != 2 or len(armies) != 2 or sum(regions) > 42 or not max(regions)
            or any(type(x) is not int or x < 0 for x in regions + armies)
            or not set(faults) <= set(seats) or not 1 <= game["rounds"] <= 100):
        raise ValueError("bad terminal state")
    raw = "NONE" if min(regions) else seats[regions.index(max(regions))]
    if raw == "NONE" and game["rounds"] != 100:
        raise ValueError("premature end")
    winner, reason = raw, "elimination"
    if raw == "NONE":
        reason = "draw"
        for values, rule in ((regions, "regions"), (armies, "armies")):
            if values[0] != values[1]:
                winner, reason = seats[values.index(max(values))], rule
                break
    tournament = winner
    if faults:
        reason = "double_forfeit" if len(faults) == 2 else "forfeit"
        winner = next((s for s in seats if s not in faults), "NONE")
    if (raw, tournament, winner, reason) != tuple(game[k] for k in
            ("raw_winner", "tournament_winner", "winner", "reason")):
        raise ValueError("inconsistent verdict")


def score(names, games):
    a, b = names
    rows = {n: dict(wins=0, losses=0, draws=0, forfeits=0) for n in names}
    for game in games:
        validate_result(game)
        for seat, name in zip(("PLR1", "PLR2"), game["players"], strict=True):
            key = "wins" if game["winner"] == seat else "draws" if game["reason"] == "draw" else "losses"
            rows[name][key] += 1
            rows[name]["forfeits"] += int(seat in game["faults"])
    for row in rows.values():
        row["win_rate"] = row["wins"] / len(games)
    x, y = rows[a]["wins"], rows[b]["wins"]
    return dict(scores=rows, match_winner=a if x > y else b if y > x else None)
