"""One public gesture or policy edit per ten seconds of simulated time."""

import re

BUILDINGS = (
    "warehouse", "granary", "lumberjack", "forester", "quarry", "mine", "fishery",
    "smokehouse", "sawmill", "smithy", "farm", "mill", "bakery", "sheep", "weaver",
    "carpenter", "market", "chapel", "firewatch", "healer", "hospital", "watchhouse", "builder",
)
GOODS = ("wood", "planks", "stone", "ore", "tools", "fish", "smoked", "wheat", "flour",
         "bread", "wool", "cloth", "furniture")
COORD = r"(?:[0-9]|[1-5][0-9]|6[0-3])"
POINT = f" {COORD} {COORD}"
ACTIONS = "|".join((
    "wait", "deliver",
    f"build (?:{'|'.join(BUILDINGS)}){POINT}",
    f"(?:road|homes|pave|lawn|flowers|path|square){POINT}(?: [xy] (?:[1-9]|1[0-9]|20))?",
    f"(?:pause|resume|remove|upgrade|lamp|fountain|statue){POINT}",
    r"tax (?:settlers|citizens) (?:[5-9][0-9]|1[0-9]{2}|200)",
    f"trade (?:{'|'.join(GOODS)}) (?:buy|sell|none) (?:[0-9]|1[0-2])",
    r"reserve (?:[0-9]|[1-9][0-9]|1[0-9]{2}|200)",
))


def parse(action):
    if type(action) is not str or not re.fullmatch(ACTIONS, action):
        raise ValueError("Invalid town command")
    verb, *args = action.split()
    if verb == "wait":
        return None
    if verb == "deliver":
        return {"type": verb}
    if verb == "reserve":
        return {"type": verb, "amount": int(args[0])}
    if verb == "tax":
        return {"type": verb, "tier": args[0], "rate": int(args[1])}
    if verb == "trade":
        return {"type": verb, "good": args[0], "mode": args[1], "amount": int(args[2])}
    if verb == "build":
        return {"type": "building", "kind": args[0], "open": False,
                "cell": {"x": int(args[1]), "y": int(args[2])}}
    cell = {"x": int(args[0]), "y": int(args[1])}
    if verb in ("remove", "upgrade"):
        return {"type": verb, "cell": cell}
    if verb in ("pause", "resume"):
        return {"type": "pause", "on": verb == "pause", "cell": cell}
    if verb in ("lamp", "fountain", "statue"):
        return {"type": "prop", "prop": verb, "cell": cell}
    axis, count = args[2:] or ["x", "1"]
    cells = [{**cell, axis: cell[axis] + i} for i in range(min(int(count), 64 - cell[axis]))]
    if verb in ("lawn", "flowers", "path", "square"):
        return {"type": "ground", "ground": verb, "cells": cells}
    return {"type": "roads" if verb == "road" else verb, "cells": cells}
