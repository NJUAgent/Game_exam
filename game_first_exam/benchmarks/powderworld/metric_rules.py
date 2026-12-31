"""Check cumulative evidence and reconstruct the native float32 rewards."""
from struct import pack, unpack

from config_schema import mapping
from instance_schema import GOALS, HORIZON, match_limit, success


def validate_metrics(final, instance):
    m = final["metrics"]
    fields = {"target_cells", "null_actions", "target_fraction", "native_return"}
    control = {"agent_steps", "settlement_steps", "control_end"}
    mapping(m, fields | control)
    goal = GOALS[instance["family"]]
    steps = final["steps"]
    cells, nulls = m["target_cells"], m["null_actions"]
    if not all(isinstance(v, list) and len(v) == steps for v in (cells, nulls)):
        raise ValueError("missing Powderworld step evidence")
    limit = match_limit(instance)
    if any(type(n) is not int or not 0 <= n <= limit for n in cells) or any(type(b) is not bool for b in nulls):
        raise ValueError("invalid target count or null action")
    active, waits = m["agent_steps"], m["settlement_steps"]
    triggers = ("time_limit", "agent_finished") if waits else ("native_terminated",)
    if (type(active) is not int or type(waits) is not int or min(active, waits) < 0
            or active + waits != steps or steps != HORIZON or final["reason"] != "native_terminated"
            or not final["terminated"] or not all(nulls[active:]) or m["control_end"] not in triggers):
        raise ValueError("inconsistent Powderworld settlement")
    total = sum(unpack("f", pack("f", n / goal.area + 0.01 * b))[0] for n, b in zip(cells, nulls))
    fraction = cells[-1] / goal.area
    if (type(m["target_fraction"]) is not float or m["target_fraction"] != fraction
            or type(m["native_return"]) is not float or m["native_return"] != total or final["return"] != total):
        raise ValueError("inconsistent Powderworld score")
    if final["success"] != success(instance["calibration"], cells):
        raise ValueError("inconsistent Powderworld completion")
