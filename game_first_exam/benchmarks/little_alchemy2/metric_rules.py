"""Validate a sealed inventory and recompute exam credit without distributing recipes."""
from config_schema import mapping
from instance_schema import points


def validate_metrics(final, instance):
    metrics = final["metrics"]
    mapping(metrics, {"discoveries", "inventory_size", "attempts", "achieved", "points", "inventory"},
            label="Little Alchemy 2 metrics")
    discoveries, size, steps = (metrics[k] for k in ("discoveries", "inventory_size", "attempts"))
    if any(type(v) is not int for v in (discoveries, size, steps)):
        raise ValueError("invalid inventory or attempt count")
    # From four starters, at most one direct discovery per step. Inventory 50
    # can add metal at step 46 and inventory 100 can add time at step 95.
    upper = steps + (steps >= 46) + (steps >= 95)
    if not 0 <= discoveries <= upper or size != 4 + discoveries or steps != final["steps"]:
        raise ValueError("inconsistent inventory growth")
    inventory = metrics["inventory"]
    required = {"water", "fire", "air", "earth"}
    if size >= 50:
        required.add("metal")
    if size >= 100:
        required.add("time")
    if (not isinstance(inventory, list) or len(inventory) != size
            or not all(isinstance(x, str) and x for x in inventory)
            or inventory != sorted(set(inventory)) or not required.issubset(inventory)):
        raise ValueError("invalid final inventory or missing milestone")
    targets = instance["targets"]
    earned = sorted(targets.keys() & set(inventory))
    score = points(discoveries, earned, targets)
    if (metrics["achieved"] != earned or type(metrics["points"]) not in (int, float)
            or metrics["points"] != score or final["return"] != (score if targets else discoveries)):
        raise ValueError("target list, points or return disagree with inventory")
    full = score == 100
    if (final["success"] is not full or final["terminated"] is not (bool(targets) and full)
            or final["truncated"] or (final["terminated"] and final["reason"] != "native_terminated")):
        raise ValueError("inconsistent completion flags")
