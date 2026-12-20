"""Check the dishes eaten, round duration and standings before scoring the round."""

import math

RANK_POINTS = (50, 20, 10, 0)
VALUES = dict(
    Salmon=100,
    Tuna=150,
    Shrimp=120,
    Ikura=180,
    Maki=70,
    Tamago=60,
    Avocado=50,
    Golden=300,
    Wasabi=0,
    Catnip=0,
)


def score(state, scores):
    if not state["eaten"]:
        return 0.0
    share = state["score"] / sum(scores)
    placing = RANK_POINTS[state["rank"] - 1] if state["done"] else 0
    return placing / 100 + min(0.5, share) * (state["ticks"] / 4501)


def check_bites(m):
    bites = m["bites"]
    if type(bites) is not list or len(bites) > 60:
        raise ValueError("Invalid bite log")
    last_tick = -22
    last_dish = None
    last_award = score = best = count = eaten = wasabi = golden = bonuses = 0
    for row in bites:
        if type(row) is not list or len(row) != 4:
            raise ValueError("Invalid bite record")
        tick, name, total, chain = row
        if (
            any(type(x) is not int or x < 0 for x in (tick, total, chain))
            or not last_tick + 75 <= tick <= m["ticks"]
            or tick % 15 != 8
            or type(name) is not str
            or name not in VALUES
        ):
            raise ValueError("Invalid bite timing or dish")
        last_tick = tick
        base = VALUES[name]
        if name == "Wasabi":
            wasabi += 1
            last_dish = None
            count = 0
        elif name != "Catnip":
            eaten += 1
            golden += int(name == "Golden")
            can_chain = name == last_dish and tick - last_award <= 240
            if chain != (count + 1 if can_chain else 1):
                # Exactly four seconds can round to either side of the native timeout.
                if not (can_chain and chain == 1 and tick - last_award == 240):
                    raise ValueError("Inconsistent chain")
            count = chain
            best = max(count, best)
            last_award, last_dish = tick, name
        if name == "Wasabi" and chain:
            raise ValueError("Wasabi must break the chain")
        # Lucky Paw doubles awards before rounding. Golden Plate adds 500 independently.
        value = base * (1, 1.25, 1.5, 2, 2.5)[min(max(chain - 1, 0), 4)]
        pending = [total - score - int(value * factor + 0.5) for factor in (1, 2)]
        possible = [x // 500 for x in pending if x >= 0 and x % 500 == 0]
        if not possible:
            raise ValueError("Inconsistent points")
        bonuses += min(possible)
        score = total
    rest = m["score"] - score
    if (
        rest < 0
        or rest % 500
        or bonuses + rest // 500 > (m["ticks"] + 360) // 900
        or (eaten, best, golden, wasabi) != (m["eaten"], m["best"], m["golden"], m["wasabiHits"])
    ):
        raise ValueError("Inconsistent plate totals")


def validate_metrics(final, instance):
    metrics = final["metrics"]
    family = instance["family"]
    for key in ("ticks", "score", "rank", "eaten", "best", "golden", "wasabiHits", "win"):
        if type(metrics[key]) is not int or metrics[key] < 0:
            raise ValueError("Invalid counter")
    if (
        metrics["family"] != family
        or metrics["ticks"] != min(4501, 15 * final["steps"])
        or metrics["done"] is not (metrics["ticks"] == 4501)
    ):
        raise ValueError("Inconsistent game clock")
    scores = metrics["scores"]
    if (
        type(scores) is not list
        or len(scores) != 4
        or any(type(s) is not int or s < 0 for s in scores)
        or scores[0] != metrics["score"]
        or metrics["rank"] != 1 + sum(s > scores[0] for s in scores)
    ):
        raise ValueError("Inconsistent standings")
    check_bites(metrics)
    value = score(metrics, scores)
    if (
        type(metrics["round_score"]) not in (int, float)
        or metrics["round_score"] != value
        or metrics["win"] != int(value == 1)
        or final["success"] != (value == 1)
        or not math.isclose(final["return"], value, abs_tol=1e-10, rel_tol=0)
        or final["terminated"] != metrics["done"]
        or final["truncated"]
    ):
        raise ValueError("Inconsistent Sushi Paws result")
