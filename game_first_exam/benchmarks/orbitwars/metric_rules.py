"""Check each turn's objectives and the final standings for the selected competition."""

# Each row sets minimum values for all post-turn states in [start, end].
CAMPAIGNS = {
    "relay": [
        dict(start=35, end=44, hold=[12, 16, 18], production=15),
        dict(start=45, end=59, hold=[12, 14, 16, 17, 18, 19], production=30),
        dict(start=60, end=90, hold=list(range(12, 20)), territory=16),
    ],
    "sectors": [
        dict(start=35, end=59, territory=8, hold=[12, 14, 26]),
        dict(start=60, end=74, territory=16, quadrant=2, production=30),
        dict(start=75, end=89, territory=22, quadrant=5, production=35),
        dict(start=90, end=100, territory=28, quadrant=6, ships=1300),
    ],
    "supply": [
        dict(start=20, end=25, territory=4, ships=120),
        dict(start=35, end=44, hold=[18, 20, 22], reserve=50, ships=300),
        dict(start=45, end=59, production=25, reserve=65, ships=550),
        dict(start=60, end=74, territory=13, reserve=100, ships=900),
        dict(start=75, end=89, quadrant=3, reserve=350, ships=1250),
        dict(start=90, end=99, quadrant=5, reserve=550, ships=2250),
        dict(start=100, end=100, quadrant=7, reserve=900, ships=3100),
    ],
    "hegemony": [
        dict(start=20, end=25, hold=[24, 32], reserve=8),
        dict(start=35, end=44, hold=[16, 24, 32], reserve=20, ships=110),
        dict(start=45, end=59, hold=[16, 24, 27, 32], territory=7, reserve=35, ships=175),
        dict(
            start=60, end=74, hold=[12, 16, 24, 26, 27, 32], quadrant=1, production=20, reserve=100
        ),
        dict(start=75, end=89, territory=20, quadrant=3, production=26, reserve=220, ships=650),
        dict(start=90, end=99, territory=31, quadrant=6, production=38, reserve=500, ships=1100),
        dict(start=100, end=100, territory=33, quadrant=8, production=40, reserve=850, ships=1700),
    ],
}


class Campaign:
    def __init__(self, family):
        self.windows = CAMPAIGNS[family]
        self.low = [None for _ in self.windows]

    def update(self, tick, values, finished):
        for i, window in enumerate(self.windows):
            if tick > window["end"] or (tick < window["start"] and not finished):
                continue
            # An early native finish freezes this state for remaining checks.
            low = self.low[i] if self.low[i] is not None else {}
            for key in window:
                if key == "hold":
                    low[key] = sorted(set(low.get(key, window[key])).intersection(values[key]))
                elif key not in ("start", "end"):
                    low[key] = min(low.get(key, values[key]), values[key])
            self.low[i] = low

    def progress(self):
        return [dict(row) if row is not None else None for row in self.low]


def campaign_complete(family, progress):
    windows = CAMPAIGNS[family]
    if len(progress) != len(windows):
        raise ValueError("Missing campaign evidence")
    for window, low in zip(windows, progress):
        if low is None:
            return False
        for key, target in window.items():
            if key == "hold":
                if not set(target).issubset(low[key]):
                    return False
            elif key not in ("start", "end") and low[key] < target:
                return False
    return True


def mission_complete(family, metrics):
    if family == "rush":
        return metrics["territory"] >= 15
    if family == "orbit":
        return metrics["orbital_production"] >= 40
    if family == "dominance":
        return metrics["territory"] >= 34 and metrics["ships"] >= 5200
    if family in CAMPAIGNS:
        return campaign_complete(family, metrics["campaign_progress"])
    return family in ("duel", "arena")


# Per-match ship allocations are in seat order, including seat zero.
SERIES = {
    "frontier": {"seeds": [120, 121], "stock": [7, 22], "opponents": ["starter"], "turns": 75},
    "economy": {
        "seeds": [810, 812, 813],
        "stock": [8, 17],
        "opponents": ["navigator"],
        "turns": 85,
        "fingerprint_digits": 10,
    },
    "duress": {
        "seeds": [867, 868, 891],
        "stock": [6, 22],
        "opponents": ["vanguard"],
        "turns": 87,
        "fingerprint_digits": 10,
    },
    "scramble": {
        "seeds": [910, 918, 919],
        "stock": [7, 14, 15, 20],
        "opponents": ["navigator", "vanguard", "starter"],
        "turns": 80,
        "fingerprint_digits": 10,
    },
    "encircled": {
        "seeds": [961, 964, 968],
        "stock": [6, 16, 16, 20],
        "opponents": ["vanguard", "navigator", "sentinel"],
        "turns": 85,
        "fingerprint_digits": 10,
    },
    "outnumbered": {
        "seeds": [1013, 1014, 1015, 1021],
        "stock": [5, 19, 19, 22],
        "opponents": ["navigator", "vanguard", "sentinel"],
        "turns": 90,
        "fingerprint_digits": 10,
    },
    "gauntlet": {
        "seeds": [1075, 1076, 1084, 1085],
        "stock": [4, 21, 21, 21],
        "opponents": ["vanguard", "navigator", "navigator"],
        "turns": 95,
        "fingerprint_digits": 10,
    },
}


def won(scores):
    """The native engine may give several leaders +1. Count only an outright win."""
    return scores[0] > max(scores[1:])


def validate_series(final, series):
    metrics = final["metrics"]
    games = metrics["completed_matches"]
    count = len(series["seeds"])
    seats = len(series["stock"])
    complete = len(games) == count
    if len(games) > count or final["terminated"] != complete or final["truncated"]:
        raise ValueError("Inconsistent series length")
    turns = wins = 0
    for i, game in enumerate(games):
        ships = game["ships"]
        if len(ships) != seats or any(type(n) is not int or n < 0 for n in ships):
            raise ValueError("Invalid ship counts")
        scores = [1 if n == max(ships) and n > 0 else -1 for n in ships]
        if game["seed"] != series["seeds"][i] or scores != game["scores"]:
            raise ValueError("Unexpected map or native result")
        if type(game["turns"]) is not int or not 1 <= game["turns"] <= series["turns"]:
            raise ValueError("Invalid match duration")
        if game["turns"] < series["turns"] and sum(n > 0 for n in ships) > 1:
            raise ValueError("Match ended with multiple surviving sides")
        turns += game["turns"]
        wins += int(won(scores))
    if complete:
        if metrics["status"] != ["DONE"] * seats or metrics["scores"] != games[-1]["scores"]:
            raise ValueError("Final match not resolved")
        if metrics["match_turn"] != games[-1]["turns"]:
            raise ValueError("Incorrect final turn")
    else:
        if metrics["status"] != ["ACTIVE"] * seats or len(metrics["scores"]) != seats:
            raise ValueError("Unexpected active players")
        if (
            type(metrics["match_turn"]) is not int
            or not 0 <= metrics["match_turn"] < series["turns"]
        ):
            raise ValueError("Invalid current turn")
        turns += metrics["match_turn"]
    if metrics["tick"] != turns or final["steps"] != turns:
        raise ValueError("Inconsistent series clock")
    if (
        final["return"] != wins
        or metrics["win"] != wins / count
        or final["success"] != (wins == count)
    ):
        raise ValueError("Result disagrees with match records")


def validate_metrics(final, instance):
    if instance["family"] in SERIES:
        return validate_series(final, SERIES[instance["family"]])
    metrics = final["metrics"]
    scores = metrics["scores"]
    seats = 2 if instance["family"] == "duel" else 4
    if len(scores) != seats or len(metrics["status"]) != seats or metrics["tick"] != final["steps"]:
        raise ValueError("Inconsistent player count or tick")
    if any(status not in ("ACTIVE", "DONE") for status in metrics["status"]):
        raise ValueError("Kaggle reported an invalid player")
    if (metrics["status"][0] == "DONE") != final["terminated"] or final["truncated"]:
        raise ValueError("Unexpected terminal status")
    win = all(s == "DONE" for s in metrics["status"]) and scores[0] > max(scores[1:])
    win = win and mission_complete(instance["family"], metrics)
    if final["success"] != win or metrics["win"] != int(win) or final["return"] != int(win):
        raise ValueError("Result disagrees with native scores")
