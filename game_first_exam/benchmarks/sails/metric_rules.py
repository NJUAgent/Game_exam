"""Settle Sails from sealed market transactions and encounter changes."""
import math

# Positive thresholds are inclusive. Cargo here describes goods still aboard.
GOALS = {
    "dock": {"visits": 1},
    "wharf": {"bought": 1, "cargo": {"Oars": 1}},
    "bay": {"bought": 2, "cargo": {"Cotton": 2, "Wheat": 1}},
    "cape": {"bought": 2, "sold": 1, "cargo": {"Cotton": 1, "Wheat": 1}, "cash": 1850},
    "coast": {"visits": 2, "cargo": {"Tools": 2, "Wheat": 3}, "cash": 1000},
    "harbors": {"visits": 2, "cargo": {"Khat": 1, "Tools": 2}, "cash": 1500},
    "circuit": {"islands": 2, "bought": 1, "sold": 1, "cash": 2300},
    "passage": {"islands": 3, "bought": 2, "sold": 2, "cash": 2800},
    "fleet": {"islands": 5, "bought": 3, "sold": 3, "cash": 4000},
    "convoy": {"islands": 8, "bought": 4, "sold": 4, "cash": 5500},
    "charter": {"islands": 11, "bought": 6, "sold": 6, "cash": 8500},
    "admiral": {"debt": True},
}
GOODS = {"Oars", "Sails", "Anchors", "Khat", "Hashish", "Opium",
         "Wheat", "Cotton", "Tools", "Weapons", "Spices", "Gold"}


def qualifies(state, family):
    for key, minimum in GOALS[family].items():
        if key == "debt":
            return state["debt"] is True
        if key == "cargo":
            if any(state["cargo"].get(good, 0) < units for good, units in minimum.items()):
                return False
        elif state[key] < minimum:
            return False
    return True


def valid_cargo(cargo):
    return (type(cargo) is dict and cargo.keys() <= GOODS
            and all(type(q) is int and q >= 0 for q in cargo.values()))


def check_encounter(cash, hold, event):
    """Native events can remove goods, steal cash or grant weapons or cotton."""
    money, cargo = event["cash"], event["cargo"]
    if type(money) is not int or money < 1 or money > cash or not valid_cargo(cargo):
        raise ValueError("Invalid encounter")
    gained = {g: q - hold.get(g, 0) for g, q in cargo.items() if q > hold.get(g, 0)}
    if gained and not (3 <= gained.get("Weapons", 0) <= 5 and len(gained) == 1
                       or 1 <= gained.get("Cotton", 0) <= 11 and len(gained) == 1):
        raise ValueError("Invalid encounter cargo")
    return money, cargo.copy()


def reconcile(metrics, steps):
    cash, hold = 2000, {}
    bought = sold = last = 0
    for event in metrics["events"]:
        step = event["step"]
        if type(step) is not int or not last < step <= steps:
            raise ValueError("Invalid log order")
        last = step
        if "encounter" in event:
            cash, hold = check_encounter(cash, hold, event["encounter"])
            continue
        trade = event["trade"]
        good, units, price = trade["good"], trade["units"], trade["price"]
        if (good not in GOODS or type(units) is not int or not units
                or type(price) is not int or price <= 0):
            raise ValueError("Invalid trade")
        before, after = trade["stock"]
        total = cash - price * units
        have = hold.get(good, 0)
        if (type(before) is not int or type(after) is not int or min(before, after) < 0
                or before - after != units or total <= 0 or have + units < 0
                or trade["cash"] != [cash, total] or trade["cargo"] != [have, have + units]):
            raise ValueError("Inconsistent purchase or sale")
        hold[good] = have + units
        cash = total
        bought += units > 0
        sold += units < 0
    if (cash, hold, bought, sold) != tuple(metrics[k] for k in ("cash", "cargo", "bought", "sold")):
        raise ValueError("Inconsistent final balance or cargo")


def validate_metrics(final, instance):
    m, steps = final["metrics"], final["steps"]
    fields = ("frames", "visits", "islands", "cash", "bought", "sold", "win")
    if (m["family"] != instance["family"] or any(type(m[k]) is not int for k in fields)
            or not steps <= m["frames"] <= steps * 1800 or not valid_cargo(m["cargo"])
            or not 0 <= m["islands"] <= m["visits"] <= steps
            or bool(m["islands"]) != bool(m["visits"])
            or (m["bought"] + m["sold"] and not m["visits"])):
        raise ValueError("Invalid voyage")
    reconcile(m, steps)
    remaining = m["remaining"]
    if (type(remaining) not in (int, float) or not math.isfinite(remaining) or not 0 <= remaining <= 900
            or remaining < 899.99 - m["frames"] / 60
            or (remaining < 1 and m["debt"] is None)
            or (m["debt"] is not None and (remaining > 1 or m["debt"] is not (m["cash"] >= 10000)))):
        raise ValueError("Inconsistent debt decision")
    won = qualifies(m, instance["family"])
    if (m["win"] != int(won) or final["success"] != won or final["return"] != int(won)
            or final["terminated"] or final["truncated"]
            or (final["reason"] == "policy_stop") != (won or m["debt"] is not None)):
        raise ValueError("Inconsistent voyage result")
