"""Check catches, sales and upgrades against the fishing goal."""

from collections import Counter
from math import ceil

TARGETS = {
    "landing": dict(days=1, earned=25, species=1, invested=20),
    "tackle": dict(days=2, earned=65, species=2, invested=63),
    "shoal": dict(days=3, earned=175, species=2, invested=163),
    "deepwater": dict(days=4, earned=310, species=3, invested=283),
    "eel": dict(days=5, earned=455, species=3, invested=420),
}
PRICES = {
    "line": (10, 100, 300, 640, 950),
    "pole": (20, 40, 99, 450, 1000),
    "sinker": (33, 120, 300, 500, 1500),
    "hook": (50, 150, 500, 900, 1600),
    "magnet": (2700,),
    "shield": (3000,),
}
VALUE = {"Basic": 5, "Basic2": 14, "Eel": 40, "Jelly": 90, "Biggo": 130, "Cthulhu": 9000}
MULTIPLIER = (1, 1.2, 1.5, 1.9, 2.3, 3)


def progress(m, family):
    goal = TARGETS[family]
    species = sum(n > 0 for n in m["landed"].values())
    invested = sum(sum(prices[: m[k]]) for k, prices in PRICES.items())
    points = (
        55 * min(1, m["earned"] / goal["earned"])
        + 20 * min(1, species / goal["species"])
        + 25 * min(1, invested / goal["invested"])
    )
    return {"species": species, "invested": invested, "score": round(points / 100, 8)}


def lost(m, family):
    return m["days"] >= TARGETS[family]["days"] and m["phase"] != "shop"


def qualifies(m, family):
    return (
        m["days"] == TARGETS[family]["days"]
        and m["phase"] == "shop"
        and progress(m, family)["score"] == 1
    )


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family, steps = instance["family"], final["steps"]
    if metrics["family"] != family or metrics["phase"] not in ("cast", "dive", "arrows", "shop"):
        raise ValueError("Fishing scenario or phase mismatch")
    if type(metrics["paid"]) is not bool or set(metrics["landed"]) != set(VALUE):
        raise ValueError("Invalid profile or species")
    for key in (
        "days",
        "ticks",
        "deepest",
        "caught",
        "missed",
        "best",
        "gold",
        "earned",
        "instant",
        "win",
        *PRICES,
    ):
        if type(metrics[key]) is not int or metrics[key] < 0:
            raise ValueError("Invalid fishing counter")
    for count in metrics["landed"].values():
        if type(count) is not int or count < 0:
            raise ValueError("Invalid species count")
    if (
        not 6 * steps <= metrics["ticks"] <= 400 * steps
        or metrics["days"] > TARGETS[family]["days"]
        or metrics["days"] > steps
        or metrics["deepest"] > 13400
        or metrics["caught"] * 4 > steps
        or metrics["best"] > metrics["caught"]
        or bool(metrics["best"]) != bool(metrics["caught"])
    ):
        raise ValueError("Inconsistent clock or catch history")
    spent = 15000 if metrics["paid"] else 0
    for kind, schedule in PRICES.items():
        if metrics[kind] > len(schedule):
            raise ValueError("Unknown equipment tier")
        spent += sum(schedule[: metrics[kind]])
    if metrics["gold"] + spent != metrics["earned"]:
        raise ValueError("Unbalanced shopping account")

    sales, pending = metrics["sales"], metrics["pending"]
    if (
        type(sales) is not list
        or len(sales) != metrics["days"]
        or type(pending) is not list
        or (pending and metrics["phase"] != "arrows")
        or (metrics["phase"] == "shop" and not sales)
    ):
        raise ValueError("Inconsistent day boundaries")
    fish = Counter(pending)
    sale_gold = previous = 0
    for i, (level, batch) in enumerate(sales):
        if (
            type(level) is not int
            or not previous <= level <= metrics["hook"]
            or (i == 0 and level != 0)
            or type(batch) is not list
        ):
            raise ValueError("Invalid sale")
        previous = level
        fish.update(batch)
        for species in batch:
            sale_gold += ceil(VALUE[species] * MULTIPLIER[level])
    largest = max([len(pending)] + [len(batch) for _, batch in sales])
    if (
        fish != Counter(metrics["landed"])
        or sum(fish.values()) != metrics["caught"]
        or metrics["earned"] != sale_gold + metrics["instant"]
        or metrics["best"] > largest
        or (not metrics["missed"] and metrics["best"] != largest)
    ):
        raise ValueError("Catch or sale mismatch")
    expected = progress(metrics, family)
    if any(type(metrics[k]) is not type(v) or metrics[k] != v for k, v in expected.items()):
        raise ValueError("Invalid expedition score")
    won = qualifies(metrics, family)
    if (
        metrics["win"] != int(won)
        or final["success"] != won
        or not abs(final["return"] - expected["score"]) < 1e-8
        or final["terminated"] != (won or lost(metrics, family))
        or final["truncated"]
    ):
        raise ValueError("Invalid fishing verdict")
