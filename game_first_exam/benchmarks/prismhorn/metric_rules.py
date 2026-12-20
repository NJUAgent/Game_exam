"""Check earnings, wave bonuses and purchases before scoring the run."""

from math import isclose

TARGETS = {
    "sprout": (1, 150),
    "orchard": (2, 550),
    "sentinel": (3, 1400),
    "shepherd": (4, 2300),
    "spectrum": (5, 3400),
}
INITIAL = ["UNMAKE", "GROW", "CHILL"]
SLOTS = ["UNMAKE", "FORGE", "WAKE", "GROW", "CHILL", "SCRY", "MEND"]
UNLOCKS = ["SCRY", "FORGE", "WAKE", "MEND"]
PRICES = {
    "REACH": (26, 22),
    "POTENCY": (30, 26),
    "RADIANCE": (24, 20),
    "VIGOUR": (22, 18),
    "FLARE": (40, 40),
}


def score(family, earnings, cleared):
    waves, goal = TARGETS[family]
    productive = sum(value > 0 for value in earnings[:cleared])
    return 0.2 * productive / waves + 0.8 * min(1, sum(earnings) / goal)


def purchase(key, upgrades, unlocked, balance):
    if key == "6":
        costs = [55, 80, 115, 160]
        if unlocked < 4 and costs[unlocked] <= balance:
            return balance - costs[unlocked], unlocked + 1
    elif key in ("1", "2", "3", "4", "5"):
        name = list(PRICES)[int(key) - 1]
        base, increment = PRICES[name]
        level = upgrades[name]
        cost = base + level * increment
        if level < (3 if name == "FLARE" else 5) and cost <= balance:
            upgrades[name] += 1
            return balance - cost, unlocked
    return balance, unlocked


def validate_metrics(final, instance):
    metrics, family = final["metrics"], instance["family"]
    limit = TARGETS[family][0]
    if (
        metrics["family"] != family
        or type(metrics["ledger"]) is not list
        or len(metrics["ledger"]) != final["steps"]
    ):
        raise ValueError("Invalid run length")
    wave, market, earnings = 1, False, [0]
    balance = ticks = flare_ticks = unlocked = 0
    elapsed = popped = killed = shards = 0
    vigour = 1.0
    upgrades = dict.fromkeys(PRICES, 0)
    for row in metrics["ledger"]:
        if wave > limit:
            raise ValueError("Input after the last valley")
        if market:
            if row == "enter":
                market = False
                elapsed = popped = killed = shards = 0
                vigour = 1 + 0.38 * upgrades["VIGOUR"]
                earnings.append(0)
            elif row in ("1", "2", "3", "4", "5", "6", "idle"):
                balance, unlocked = purchase(row, upgrades, unlocked, balance)
            else:
                raise ValueError("Unknown shop event")
            continue
        if type(row) is not list or len(row) != 4 or any(type(v) is not int or v < 0 for v in row):
            raise ValueError("Invalid play event")
        flare, blooms, blights, gain = row
        # The floating-point countdown reaches zero on the next tick.
        length = (32 + 3 * wave) * 60 + 1
        duration = min(15, length - elapsed)
        elapsed += duration
        ticks += duration
        market = elapsed == length
        cost = (0.34 - 0.07 * upgrades["FLARE"]) / 60
        if (
            flare > duration
            or (flare and vigour - (flare - 1) * cost <= 0.06)
            or (0 < flare < duration and vigour - flare * cost > 0.060001)
        ):
            raise ValueError("Invalid flare use")
        flare_ticks += flare
        vigour -= flare * cost
        bonus = 12 + wave * 6 if market else 0
        active = gain - bonus
        popped += blooms
        killed += blights
        if blooms > 5 + int(0.9 * wave) or killed > 1 + elapsed // int((2.6 - 0.12 * wave) * 60):
            raise ValueError("Impossible object totals")
        base = 7 + 4 * upgrades["RADIANCE"]
        geode = 30 + 10 * upgrades["RADIANCE"]
        possible = wave // 2 - shards if unlocked >= 2 else 0
        low = blooms * base + 6 * blights
        high = blooms * round(base * (2.5 if unlocked else 1)) + 10 * blights
        for n in range(possible + 1):
            if low <= active - n * geode <= high:
                shards += n
                break
        else:
            raise ValueError("Invalid native Light award")
        balance += gain
        earnings[-1] += active
        if market:
            wave += 1

    order = INITIAL + UNLOCKS[:unlocked]
    counters = {
        "wave": wave,
        "ticks": ticks,
        "flare_ticks": flare_ticks,
        "popped": popped,
        "killed": killed,
        "light": balance,
        "cleared": wave - 1,
    }
    if any(type(metrics[k]) is not int or metrics[k] != v for k, v in counters.items()):
        raise ValueError("Wave counters disagree with the ledger")
    if (
        metrics["screen"] != ("prism" if market else "play")
        or metrics["bands"] != [band for band in SLOTS if band in order]
        or metrics["earnings"] != earnings
        or metrics["upgrades"] != upgrades
        or type(metrics["vigour"]) not in (int, float)
        or not isclose(metrics["vigour"], vigour, abs_tol=1e-6)
    ):
        raise ValueError("Inconsistent native state")
    expected = score(family, earnings, wave - 1)
    if (
        type(metrics["score"]) not in (int, float)
        or metrics["score"] != expected
        or type(metrics["win"]) is not int
        or metrics["win"] != int(expected == 1)
        or final["success"] != (expected == 1)
        or abs(final["return"] - expected) > 1e-9
        or final["terminated"] != (wave > limit)
        or final["truncated"]
    ):
        raise ValueError("Inconsistent PRISMHORN result")
