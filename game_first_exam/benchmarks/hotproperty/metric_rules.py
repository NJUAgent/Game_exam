"""Check water pickups, equipment changes and fire damage against the rescue goal."""

from math import isclose, isfinite

TARGET = dict(extinguished=18, saved=60000, level=3, max_lost=0, max_active=0)
TOTAL = 374330
WINDOWS = 108


def rescue_score(m):
    if not m["poured"] or not m["extinguished"]:
        return 0.0
    exposed = m["saved"] + m["lost"] + m["at_risk"]
    protected = m["saved"] / max(TARGET["saved"], exposed)
    fires = min(1, m["extinguished"] / TARGET["extinguished"])
    levels = 0 if m["end"] else min(2, m["level"] - 1)
    return (50 * protected + 30 * fires + 10 * levels) / 100


def check_awards(m, steps):
    if type(m["awards"]) is not list or len(m["awards"]) > steps:
        raise ValueError("Invalid award log")
    totals = [0, 0, 0, 0]
    last = 0
    for row in m["awards"]:
        if type(row) is not list or len(row) != 5 or any(type(v) is not int or v < 0 for v in row):
            raise ValueError("Invalid award entry")
        step, outs, saved, burnt, lost = row
        if not last < step <= steps or not 1 <= outs + burnt <= WINDOWS:
            raise ValueError("Unexpected award order or count")
        for count, price in ((outs, saved), (burnt, lost)):
            if price % 10 or not 2400 * count <= price <= 5000 * count:
                raise ValueError("Inconsistent native window value")
        last = step
        totals = [a + b for a, b in zip(totals, row[1:])]
    if totals != [m[k] for k in ("extinguished", "saved", "burnt", "lost")]:
        raise ValueError("Inconsistent incident totals")


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    for key in (
        "ticks",
        "level",
        "capacity",
        "upgraded_at",
        "extinguished",
        "saved",
        "burnt",
        "lost",
        "total",
        "active",
        "at_risk",
        "win",
    ):
        if type(metrics[key]) is not int or metrics[key] < 0:
            raise ValueError("Invalid native counter")
    for key in ("river_litres", "water", "supply_gain", "poured", "height_y", "hp"):
        if type(metrics[key]) not in (int, float) or not isfinite(metrics[key]) or metrics[key] < 0:
            raise ValueError("Invalid native gauge")
    steps = final["steps"]
    ticks = metrics["ticks"]
    end = metrics["end"]
    if (
        metrics["family"] != family
        or end not in (None, "lost", "heli")
        or not 0 <= steps * 30 - ticks <= (29 if end else 0)
        or metrics["level"] != 1 + ticks // 1800
    ):
        raise ValueError("Unexpected mission, level or clock")
    if (
        metrics["total"] != TOTAL
        or metrics["burnt"] + metrics["active"] > WINDOWS
        or metrics["lost"] > TOTAL
        or (metrics["lost"] * 2 >= TOTAL) != (end == "lost")
        or metrics["hp"] > 100
        or (end == "heli" and metrics["hp"] != 0)
        or not 60 <= metrics["height_y"] <= 462
    ):
        raise ValueError("Invalid damage evidence")
    if (
        metrics["at_risk"] % 10
        or not 2400 * metrics["active"] <= metrics["at_risk"] <= 5000 * metrics["active"]
        or metrics["at_risk"] + metrics["lost"] > TOTAL
    ):
        raise ValueError("Inconsistent value of active fires")
    check_awards(metrics, steps)

    # The second delivery is beyond every mission's action budget.
    when = metrics["upgraded_at"]
    if when:
        if (
            not 2198 <= when <= min(ticks, 3309)
            or metrics["capacity"] != 240
            or not 40 <= metrics["supply_gain"] <= 240
        ):
            raise ValueError("Invalid delivery")
    elif metrics["capacity"] != 200 or metrics["supply_gain"]:
        raise ValueError("Unexpected supply water")
    balance = 200 + metrics["river_litres"] + metrics["supply_gain"] - metrics["poured"]
    if (
        metrics["water"] > metrics["capacity"]
        or abs(balance - metrics["water"]) > 0.002
        or metrics["poured"] / 1.3 + metrics["river_litres"] / 3 > ticks + 0.002
    ):
        raise ValueError("Inconsistent bucket accounting")
    value = rescue_score(metrics)
    won = value == 1
    if (
        type(metrics["rescue_score"]) not in (int, float)
        or metrics["rescue_score"] != value
        or metrics["win"] != int(won)
        or final["success"] != won
        or not isclose(final["return"], value, rel_tol=0, abs_tol=1e-10)
        or final["terminated"] != (won or end is not None)
        or final["truncated"]
    ):
        raise ValueError("Inconsistent Hot Property result")
