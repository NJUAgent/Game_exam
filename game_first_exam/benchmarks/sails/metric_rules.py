"""Replay the trades to verify the final inventory, cash and sales targets."""

from copy import deepcopy
from hashlib import sha256
import json

# Original stream, port count, cash floor, destination, minimum visits and final cargo.
TARGETS = {
    "dock": (42, 3, 2627, 1, 2, {}),
    "wharf": (43, 4, 2461, 1, 3, {}),
    "bay": (44, 5, 5473, 3, 5, {"Cotton": 10}),
    "cape": (45, 6, 3150, 5, 6, {"Wheat": 44}),
    "coast": (46, 7, 3400, 0, 5, {}),
    "harbors": (47, 8, 6100, 2, 7, {"Gold": 1}),
    "circuit": (48, 9, 20900, 1, 8, {"Wheat": 40}),
    "passage": (49, 9, 5210, 1, 7, {}),
    "fleet": (50, 9, 24400, 2, 7, {}),
    "convoy": (51, 9, 6650, 1, 8, {}),
    "charter": (52, 9, 7350, 4, 9, {}),
    "admiral": (53, 9, 21800, 5, 9, {}),
}

CEILINGS = {"bay": 5823}
CONTRACTS = {"bay": [(2, 9, 1, "Spices", {"Wheat": 47, "Spices": 3}, 5783, 6483)]}

# Descending profit floors, delivered units, suppliers, customers, union of ports.
PORTFOLIOS = {
    "cape": ((1000, 450), 20, 3, 2, 5),
    "coast": ((500, 360, 300), 20, 3, 3, 5),
    "harbors": ((4100, 1900, 470), 27, 4, 2, 6),
    "circuit": ((11000, 5900, 870, 300), 23, 4, 4, 7),
    "passage": ((900, 700, 650, 600), 93, 4, 3, 5),
    "fleet": ((14000, 6100, 240, 180, 100), 39, 4, 5, 7),
    "convoy": ((1700, 1050, 760, 475, 285), 95, 6, 4, 7),
    "charter": ((1500, 1225, 1050, 690, 300), 155, 7, 3, 9),
    "admiral": ((9300, 7600, 1250, 210, 130), 128, 6, 4, 9),
}

MARKETS = {
    "bay": "85e25b1d7944f3143c85989965a8d1377f30289e8aaedf1c2b14696b464fd6c0",
    "cape": "e7df3e6af6acedb6d23486d47c77bb33a0ff973eb310af842c184e0d6812fb0d",
    "coast": "2a942054d7638bf130c116ca30199a5ceaeb0736b8430487e081fba4a0d9279f",
    "harbors": "8a844977a7e8371f6f8a3bba3de35e6f12f58fcaec0e63ecf2facb848dddb333",
    "circuit": "d58a82a816682f7b333dbda9318cabbada2bd8f88d9b9c429b4919a3160d2fae",
    "passage": "81b33f9d0e9496740539e715d329ab5c231cac5ab816bc5447c8272b0f457325",
    "fleet": "baef8ce1a1d73f162bc52913354fc56245f4e91958ba4856e18ad9bde2cb5fc6",
    "convoy": "cc63bbd62560d402dd9e22e3ff8cc5ea7c87160efc4caafa5c21c9a28ca3eee5",
    "charter": "7227f8e3873fc8624a82e70fed0e5b6ca98775efd2376cafde5e906cdb7e1333",
    "admiral": "b4958216704e8ec1906ad0702247f2b4688701daf197fc85f6b650234ccfb087",
}

ACTIONS = [f"sail{i}" for i in range(9)] + [
    f"{good}:{qty}" for good in ("Wheat", "Cotton", "Tools", "Spices", "Gold") for qty in (99, -99)
]


def cargo(hold):
    return {k: v for k, v in hold.items() if v}


def deadline(family, completed):
    contracts = CONTRACTS.get(family, ())
    if completed < len(contracts):
        return contracts[completed][1]
    return None


def record_sale(family, deliveries, step, action, previous, current):
    contracts = CONTRACTS.get(family, ())
    if len(deliveries) == len(contracts):
        return
    start, stop, port, good, manifest, low, high = contracts[len(deliveries)]
    if (
        start <= step <= stop
        and previous["port"] == current["port"] == port
        and action == good + ":-99"
        and cargo(previous["hold"]) == manifest
        and manifest[good] - current["hold"].get(good, 0) == min(99, manifest[good])
        and low <= current["cash"] <= high
    ):
        deliveries.append(step)


def ledger(opening, ports, hold):
    """Net changes eliminate same-port churn without imposing an itinerary."""
    profits, suppliers, customers, units = {}, set(), set(), 0
    for good in ("Wheat", "Cotton", "Tools", "Spices", "Gold"):
        if hold.get(good, 0):
            continue
        changes = {
            i: ports[i][good]["q"] - row[good]["q"] for i, row in enumerate(opening) if good in row
        }
        profit = sum(delta * opening[i][good]["p"] for i, delta in changes.items())
        if profit <= 0:
            continue
        profits[good] = profit
        for port, delta in changes.items():
            if delta < 0:
                suppliers.add(port)
            if delta > 0:
                units += delta
                customers.add(port)
    return {
        "profits": profits,
        "units": units,
        "suppliers": sorted(suppliers),
        "customers": sorted(customers),
    }


def portfolio_met(book, family):
    floors, units, suppliers, customers, active = PORTFOLIOS[family]
    ranked = sorted(book["profits"].values(), reverse=True)
    return (
        len(ranked) >= len(floors)
        and all(value >= floor for value, floor in zip(ranked, floors))
        and book["units"] >= units
        and len(book["suppliers"]) >= suppliers
        and len(book["customers"]) >= customers
        and len(set(book["suppliers"]) | set(book["customers"])) >= active
    )


def qualifies(state, family):
    _, _, cash, port, count, hold = TARGETS[family]
    return (
        (family not in PORTFOLIOS or state["phase"] == "trade")
        and len(state.get("delivery_steps", [])) == len(CONTRACTS.get(family, ()))
        and cash <= state["cash"] <= CEILINGS.get(family, state["cash"])
        and state["port"] == port
        and len(state["visited"]) >= count
        and cargo(state["hold"]) == hold
        and (family not in PORTFOLIOS or portfolio_met(state["ledger"], family))
    )


def reconcile(m, family, steps):
    """Rebuild the order book from pinned quotes and public commands."""
    opening = json.dumps(m["opening"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    if sha256(opening.encode()).hexdigest() != MARKETS[family]:
        raise ValueError("Unexpected opening market")
    if type(m["orders"]) is not list or len(m["orders"]) != steps:
        raise ValueError("Missing or extra market orders")
    markets = deepcopy(m["opening"])
    state = {"cash": 2000, "port": 0, "hold": {}, "visited": [0]}
    if family in CONTRACTS:
        state["delivery_steps"] = []
    else:
        state.update(phase="survey", survey_steps=0)
        state["ledger"] = ledger(m["opening"], markets, state["hold"])
    for step, action in enumerate(m["orders"], 1):
        due = deadline(family, len(state.get("delivery_steps", ())))
        if action not in ACTIONS or (due is not None and step > due) or qualifies(state, family):
            raise ValueError("Invalid or late order")
        surveying = state.get("phase") == "survey"
        if surveying:
            state["survey_steps"] += 1
        if action.startswith("sail"):
            to = int(action[4:])
            if to < len(markets):
                state["port"] = to
                state["visited"] = sorted(set(state["visited"]) | {to})
                if surveying and to == 0 and len(state["visited"]) == len(markets):
                    state.update(phase="trade", visited=[0])
            continue
        if surveying:
            continue
        good, qty = action.split(":")
        listing = markets[state["port"]].get(good)
        if not listing:
            continue
        held = state["hold"].get(good, 0)
        if qty == "99":
            delta = min(99, listing["q"], (state["cash"] - 1) // listing["p"])
        else:
            delta = -min(99, held)
        if delta:
            previous = {**state, "hold": dict(state["hold"])}
            state["cash"] -= delta * listing["p"]
            state["hold"][good] = held + delta
            listing["q"] -= delta
            if family in CONTRACTS:
                record_sale(family, state["delivery_steps"], step, action, previous, state)
            else:
                state["ledger"] = ledger(m["opening"], markets, state["hold"])
    actual = {key: m[key] for key in state}
    if json.dumps(actual, sort_keys=True, allow_nan=False) != json.dumps(state, sort_keys=True):
        raise ValueError("Inconsistent sales ledger")
    due = deadline(family, len(state.get("delivery_steps", ())))
    return due is not None and steps >= due


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    if (
        not set(metrics["visited"]) <= set(range(TARGETS[family][1]))
        or metrics["visited"] != sorted(set(metrics["visited"]))
        or 0 not in metrics["visited"]
        or any(type(i) is not int for i in metrics["visited"])
    ):
        raise ValueError("Invalid cargo or cash: visited ports")
    if (
        type(metrics["port"]) is not int
        or metrics["port"] not in metrics["visited"]
        or len(metrics["visited"]) > final["steps"] + 1
        or metrics["family"] != family
    ):
        raise ValueError("Invalid cargo or cash: current port or voyage")
    if type(metrics["cash"]) is not int or metrics["cash"] <= 0:
        raise ValueError("Invalid cargo or cash: cash balance")
    if (
        type(metrics["hold"]) is not dict
        or type(metrics["win"]) is not int
        or not set(metrics["hold"]) <= {"Wheat", "Cotton", "Tools", "Spices", "Gold"}
        or any(type(q) is not int or q < 0 for q in metrics["hold"].values())
    ):
        raise ValueError("Invalid cargo or cash")
    expired = family in MARKETS and reconcile(metrics, family, final["steps"])
    won = qualifies(metrics, family)
    if (
        won
        and final["steps"] < 3
        or metrics["win"] != int(won)
        or final["success"] != won
        or final["return"] != int(won)
        or final["truncated"]
        or final["terminated"] != (won or expired)
    ):
        raise ValueError("Inconsistent market result")
