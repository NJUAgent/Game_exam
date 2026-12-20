"""Check how much of the mansion was explored, what was stolen and whether the player escaped."""

# Native level, loot count, discoverable tiles, tiles seen at spawn, width,
# height and guard count. These are fixed by the standard instances.
MANSIONS = {
    "purse": (1, 2, 154, 19, 23, 18, 0),
    "survey": (2, 3, 210, 20, 21, 21, 1),
    "escape": (3, 5, 303, 75, 31, 20, 3),
    "shadow": (4, 5, 357, 39, 31, 23, 3),
    "vault": (5, 9, 471, 23, 31, 34, 5),
}

COUNTERS = (
    "level",
    "turns",
    "x",
    "y",
    "hp",
    "loot",
    "total",
    "mapped",
    "seen",
    "cells",
    "spotted",
    "knockouts",
)
FLAGS = ("ready", "escaped", "key")


def score(m):
    collection = 0.25 * m["loot"] / m["total"]
    if not m["escaped"]:
        return collection
    return 0.60 + collection + 0.15 / (1 + m["spotted"])


def closed(m):
    return m["escaped"] or m["hp"] == 0


def validate_metrics(final, instance):
    metrics, family, steps = final["metrics"], instance["family"], final["steps"]
    if metrics["family"] != family:
        raise ValueError("Mansion mismatch")
    for k in COUNTERS + ("win",):
        if type(metrics[k]) is not int or metrics[k] < 0:
            raise ValueError("Invalid counter")
    for k in FLAGS:
        if type(metrics[k]) is not bool:
            raise ValueError("Invalid game flag")

    level, total, cells, initial, width, height, guards = MANSIONS[family]
    if (metrics["level"], metrics["total"], metrics["cells"]) != (level, total, cells):
        raise ValueError("Map or loot supply mismatch")
    if (
        not initial <= metrics["seen"] <= cells
        or metrics["mapped"] != 100 * metrics["seen"] // cells
        or metrics["loot"] > total
        or metrics["ready"] != (metrics["seen"] == cells and metrics["loot"] == total)
    ):
        raise ValueError("Inconsistent loot or coverage")
    x, y, turns = metrics["x"], metrics["y"], metrics["turns"]
    if (
        x >= width
        or y >= height
        or turns + int(metrics["escaped"]) > steps
        or metrics["loot"] > 2 * turns
        or metrics["knockouts"] > turns
        or metrics["spotted"] > guards * turns
        or (turns == 0 and metrics["seen"] != initial)
    ):
        raise ValueError("Impossible position or turn counters")
    if (
        metrics["hp"] > 5
        or (not metrics["spotted"] and metrics["hp"] != 5)
        or (not guards and metrics["knockouts"])
        or (metrics["key"] and (level != 5 or not turns))
    ):
        raise ValueError("Invalid guard history")
    if metrics["escaped"] and (
        not metrics["ready"]
        or not metrics["hp"]
        or (x not in (0, width - 1) and y not in (0, height - 1))
    ):
        raise ValueError("Invalid exit")
    expected = score(metrics)
    if (
        type(metrics["score"]) not in (int, float)
        or metrics["score"] != expected
        or metrics["win"] != int(expected == 1)
        or final["success"] != (expected == 1)
        or abs(final["return"] - expected) > 1e-9
        or final["terminated"] != closed(metrics)
        or final["truncated"]
    ):
        raise ValueError("Inconsistent result")
