"""Check the native counters and per-action credits in sealed live evidence."""
from config_schema import mapping
from instance_schema import GEMS, ROOMS


def validate_metrics(final, instance):
    m = final["metrics"]
    mapping(m, {"gems_collected", "rooms_visited", "action_count", "credits", "game_status", "rejected_commands"})
    for key in ("gems_collected", "rooms_visited", "action_count", "rejected_commands"):
        if type(m[key]) is not int or m[key] < 0:
            raise ValueError("invalid MazeBench counter")
    moves = m["action_count"]
    if moves + m["rejected_commands"] != final["steps"] or not 1 <= m["rooms_visited"] <= min(ROOMS, moves + 1):
        raise ValueError("inconsistent MazeBench action or visit count")
    if not isinstance(m["credits"], list):
        raise ValueError("expected native gem credits")
    last = total = 0
    for item in m["credits"]:
        if (not isinstance(item, list) or len(item) != 2 or any(type(n) is not int for n in item)
                or not last < item[0] <= moves or item[1] <= 0):
            raise ValueError("invalid gem credit")
        last = item[0]
        total += item[1]
    if total > GEMS or total != m["gems_collected"] or total != final["return"]:
        raise ValueError("inconsistent gem score")
    won = total == GEMS
    status = m["game_status"]
    if (status not in {"playing", "dead", "won"} or (status == "won") != won
            or (won and (last != moves or final["reason"] != "native_terminated"))
            or final["truncated"] or final["budget_exhausted"]
            or final["success"] != won or final["terminated"] != won):
        raise ValueError("inconsistent MazeBench end state")
