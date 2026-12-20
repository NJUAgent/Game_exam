"""Check the town census and progress toward the selected development goal."""

from math import isclose

YEAR = 450
YEARS = 6
GOALS = {"residents": 50, "food": 15, "approval": 35, "rank": 1}
WEIGHTS = {"residents": 25, "food": 20, "approval": 15, "rank": 20, "orders": 20}
GOODS = {
    "wood",
    "planks",
    "stone",
    "ore",
    "tools",
    "fish",
    "smoked",
    "wheat",
    "flour",
    "bread",
    "wool",
    "cloth",
    "furniture",
}
NEEDS = ("food", "bread", "cloth", "faith", "furniture")


def progress(state):
    c = state["census"]
    return {
        "residents": c["settlers"] + c["citizens"],
        "food": c["food"],
        "approval": state["approval"],
        "rank": state["rank"],
        "orders": state["orders"],
    }


def target(year):
    return {**GOALS, "orders": year}


def annual(row, year):
    goals = target(year)
    return sum(
        weight * min(1, max(0, row[key]) / goals[key])
        for key, weight in WEIGHTS.items()
        if key != "approval" or row["residents"]
    )


def development(state, years):
    points = sum(annual(row, i) for i, row in enumerate(years, 1))
    fraction = (state["seconds"] % YEAR) / YEAR
    if fraction and state["state"] == "playing":
        points += fraction * annual(progress(state), len(years) + 1)
    return points / (YEARS * 100)


def integer(value, lo=0, hi=None):
    if type(value) is not int or value < lo or (hi is not None and value > hi):
        raise ValueError("Out of range town counter")


def check_census(rows, census):
    if type(rows) is not list or len(rows) > 4096:
        raise ValueError("Malformed household list")
    seen = set()
    totals = dict.fromkeys(("homes", "settlers", "citizens", "burghers", *NEEDS), 0)
    for item in rows:
        if type(item) is not list or len(item) != 6:
            raise ValueError("Malformed household")
        x, y, symbol, people, needs, appeal = item
        integer(x, 0, 63)
        integer(y, 0, 63)
        integer(appeal, -10000)
        if (x, y) in seen or symbol not in ("1", "2", "3", "h", "x"):
            raise ValueError("Duplicate or unknown home")
        seen.add((x, y))
        if (
            type(needs) is not str
            or len(needs) != 5
            or any(n not in ("-", letter) for n, letter in zip(needs, "FBCRT"))
        ):
            raise ValueError("Unknown household needs")
        if symbol in ("h", "x"):
            integer(people, 0, 0)
            continue
        integer(people, 0, 4 * int(symbol))
        totals["homes"] += 1
        totals["settlers" if symbol == "1" else "citizens"] += people
        if symbol == "3":
            totals["burghers"] += people
        for key, n in zip(NEEDS, needs):
            totals[key] += int(n != "-")
    for value in census.values():
        integer(value)
    if any(census[k] != v for k, v in totals.items()):
        raise ValueError("Census disagrees with houses")


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    if metrics["family"] != family:
        raise ValueError("Wrong charter objective")
    integer(metrics["win"], 0, 1)
    integer(metrics["approval"], -100, 100)
    integer(metrics["coins"], -(10**9))
    seconds = metrics["seconds"]
    integer(seconds)
    lost = metrics["state"] == "lost"
    reasons = {
        "lost": ("bankrupt", "revolt", "abandoned", "dismissed"),
        "over": ("over",),
        "playing": ("none",),
    }
    if (
        metrics["state"] not in reasons
        or metrics["reason"] not in reasons[metrics["state"]]
        or seconds > YEAR * YEARS
        or (not lost and (metrics["state"] == "over") != (seconds == YEAR * YEARS))
        or not 0 <= final["steps"] * 10 - seconds <= (9 if lost else 0)
    ):
        raise ValueError("Inconsistent game clock or fate")
    integer(metrics["rank"], 0, min(3, seconds // 120))
    integer(metrics["orders"], 0, seconds // 270)
    check_census(metrics["houses"], metrics["census"])
    made = metrics["made"]
    if seconds < 30:
        if made is not None:
            raise ValueError("Premature production report")
    else:
        if type(made) is not dict or set(made) != GOODS:
            raise ValueError("Incomplete production report")
        for value in made.values():
            integer(value)
        if seconds >= 60 and made["bread"] % 2:
            raise ValueError("Bread is produced in pairs")
    years = metrics["years"]
    completed = (seconds - int(lost)) // YEAR
    if type(years) is not list or len(years) != completed:
        raise ValueError("Missing or repeated annual report")
    rank = orders = 0
    for i, row in enumerate(years, 1):
        if not isinstance(row, dict) or set(row) != set(WEIGHTS):
            raise ValueError("Unknown annual series")
        integer(row["residents"], 0, 4096 * 12)
        integer(row["food"], 0, 4096)
        integer(row["approval"], -100, 100)
        integer(row["rank"], rank, 3)
        integer(row["orders"], orders, i * YEAR // 270)
        rank, orders = row["rank"], row["orders"]
    if (
        rank > metrics["rank"]
        or orders > metrics["orders"]
        or (years and not lost and seconds % YEAR == 0 and years[-1] != progress(metrics))
    ):
        raise ValueError("Annual report conflicts with the final census")
    value = development(metrics, years)
    if (
        type(metrics["development"]) not in (int, float)
        or metrics["development"] != value
        or metrics["win"] != int(value == 1)
        or final["success"] != (value == 1)
        or not isclose(final["return"], value, abs_tol=1e-10, rel_tol=0)
        or final["terminated"] != (metrics["state"] != "playing")
        or final["truncated"]
    ):
        raise ValueError("Inconsistent town verdict")
