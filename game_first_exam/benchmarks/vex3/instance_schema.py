SCHEMA_VERSION = "1.0.0"
BENCHMARK = "vex3"
FIELDS = {"early_stop_policy", "engine_commit", "level"}
METRICS = {"progress"}
PROFILES = {"native-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(value):
    if value["early_stop_policy"] != "first-death-or-final-milestone":
        raise ValueError("Unknown evaluation stop policy")
    if value["seed"] != 42 or value["engine_commit"] != "e5ddb16df85b91a1d17bb0577621cc7c5e65d738":
        raise ValueError("unknown GameWorld-Games version")
    if (value["env_id"], value["max_steps"]) != ('vex-3', 1500):
        raise ValueError("Unexpected engine or action budget")
    if value["metric_spec"] != {"primary": "progress", "reducer": "family_macro",
                               "reducer_version": "1.0.0", "success_label": "native_target_reached"}:
        raise ValueError("Unexpected milestone metric")
    levels = {'conveyors': 4, 'tower-flags': 6, 'wall-climb': 3, 'saw-pillars': 5, 'act-one': 1}
    if type(value["level"]) is not int or levels.get(value["family"]) != value["level"]:
        raise ValueError("unexpected act number")


POINTS = {4: (15, 30, 55), 6: (20, 80), 3: (20, 30, 50), 5: (20, 30, 50), 1: (10, 10, 15, 15, 50)}


def reached(act, index, event):
    """Match the next ordered milestone against a living native player sample."""
    if event["deaths"] != 0:
        return False
    if act == 1:
        return event["checkpoints"] > index if index < 4 else event["exit"]
    if act == 6:
        return event["flag"] == (2, 3)[index]
    x, y = event["x"], event["y"]
    grounded = event["state"] in ("0", "1", "4") and event["vy"] == 0
    if act == 3:
        return (y < 557, event["flag"] == 0, grounded and 567 <= x <= 667 and abs(y - 457) < 1)[index]
    if act == 4:
        return (x >= 690 and y <= 271, grounded and 695 <= x <= 795 and abs(y - 470) < 1,
                grounded and x <= 640 and abs(y - 470) < 1)[index]
    left, top = ((864, 240), (1064, 190), (1264, 140))[index]
    return (grounded and left <= x <= left + 100 and abs(y - top) < 1
            and (index != 2 or event["flag"] == 1))
