"""Validate the native controller milestone against the trusted tick ledger."""
import json

from config_schema import HASH, mapping
from instance_schema import CHECK_TICK, ROOMS, objective, targets


def validate_pair(pair):
    if (type(pair) is not list or len(pair) != 2
            or any(type(v) is not int or v < 0 for v in pair)):
        raise ValueError("invalid worker counters")


def validate_assignment(m, room, ticks):
    goal = targets(room, m["assignment"])
    digest, turn = m["plan_sha256"], m["round"]
    if digest is not None or turn is not None:
        if (not isinstance(digest, str) or not HASH.fullmatch(digest)
                or type(turn) is not int or turn not in (1, 2, 3)):
            raise ValueError("invalid plan binding")
    expected = goal if goal["id"] and ticks >= goal["issued_at"] else None
    if json.dumps(m["order"], sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("missing, premature or incorrect order")
    snap = m["checkpoint"]
    if not goal["checkpoint"] or ticks < CHECK_TICK:
        if snap is not None:
            raise ValueError("unexpected checkpoint")
        return
    mapping(snap, {"ticks", "delivered", "upgraded", "built"}, label="Screeps checkpoint")
    if (type(snap["ticks"]) is not int or snap["ticks"] != CHECK_TICK
            or type(snap["built"]) is not int or not 0 <= snap["built"] <= m["built"]):
        raise ValueError("invalid checkpoint tick or road")
    remaining = ticks - CHECK_TICK
    for key, cap in (("delivered", 50), ("upgraded", 1)):
        validate_pair(snap[key])
        if any(not 0 <= end - start <= remaining * cap for start, end in zip(snap[key], m[key])):
            raise ValueError("inconsistent checkpoint counters")
    if (m["built"] - snap["built"] > 10 * remaining
            or sum(snap["delivered"]) + sum(snap["upgraded"]) + snap["built"] > sum(ROOMS[room]["energy"])):
        raise ValueError("inconsistent construction or pre-refill energy")


def validate_metrics(final, instance):
    metrics = final["metrics"]
    layout = ROOMS[instance["env_id"]]
    extra = {"delivered", "upgraded", "objective_fraction", "assignment", "order", "checkpoint",
             "plan_sha256", "round"}
    work = layout["work"]
    if work:
        extra.add("built")
    mapping(metrics, {"success", "controller_level", "controller_progress", "ticks_to_level_2", "native_ticks"} | extra,
            label="Screeps metrics")
    level, progress = metrics["controller_level"], metrics["controller_progress"]
    reached = metrics["ticks_to_level_2"]
    if type(level) is not int or not 0 <= level <= 8 or type(progress) is not int or progress < 0:
        raise ValueError("invalid native controller state")
    if type(metrics["native_ticks"]) is not int or metrics["native_ticks"] != final["steps"]:
        raise ValueError("native tick count disagrees with the ledger")
    if reached is not None and (type(reached) is not int or not 1 <= reached <= metrics["native_ticks"]):
        raise ValueError("invalid controller milestone tick")
    won = reached is not None
    if (level != (2 if won else 1) or (won and reached != final["steps"])
            or progress > (1 if won else 199)):
        raise ValueError("invalid exam termination")
    for key in ("delivered", "upgraded"):
        validate_pair(metrics[key])
    delivered, upgraded = metrics["delivered"], metrics["upgraded"]
    built = metrics.get("built", 0)
    if type(built) is not int or not 0 <= built <= work:
        raise ValueError("invalid road progress")
    # A worker can perform only one intent per tick. Harvest produces at
    # most 2, a delivery carries at most 50 and a build spends at most 5.
    available = max(0, final["steps"] - 9)
    spent = sum(delivered) + sum(upgraded) + built
    non_harvest = sum(upgraded) + sum((d + 49) // 50 for d in delivered) + (built + 4) // 5
    if (sum(upgraded) != (200 if won else progress)
            or (spent + 1) // 2 + non_harvest > 2 * available
            or any((d + u + 1) // 2 + u + (d + 49) // 50 > available for d, u in zip(delivered, upgraded))):
        raise ValueError("inconsistent worker ledger")
    validate_assignment(metrics, instance["env_id"], final["steps"])
    fraction = objective(instance["env_id"], level, progress, delivered, upgraded, built,
                         number=metrics["assignment"], checkpoint=metrics["checkpoint"])
    if type(metrics["objective_fraction"]) not in (float, int) or metrics["objective_fraction"] != fraction:
        raise ValueError("wrong Screeps objective fraction")
    won = won and fraction == 1
    if final["success"] != won or type(metrics["success"]) is not int or (
        metrics["success"] != int(won) or final["return"] != int(won) or final["terminated"] != (reached is not None)
    ):
        raise ValueError("inconsistent Screeps controller milestone")
