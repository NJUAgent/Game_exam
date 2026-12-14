"""Frozen native kitchens and Game Exam scoring targets."""
SCHEMA_VERSION = "1.0.0"
BENCHMARK = "overcooked"
FIELDS = {"engine_version", "native_max_steps", "control", "target_deliveries"}
METRICS = {"success", "native_return", "deliveries"}
PROFILES = {"kitchen-state-v1"}
REDUCERS = {("family_macro", "1.0.0")}
SETTINGS = {"joint-kitchen": ("cramped_room", "joint", 200, 2),
            "partner-kitchen": ("asymmetric_advantages", "single", 200, 2)}


def validate(value):
    actual = (value["env_id"], value["control"], value["native_max_steps"], value["target_deliveries"])
    if value["engine_version"] != "1.1.0" or actual != SETTINGS.get(value["family"]):
        raise ValueError("unknown frozen Overcooked configuration")
    if (type(value["native_max_steps"]) is not int or type(value["target_deliveries"]) is not int
            or value["max_steps"] is not None):
        raise ValueError("invalid native horizon or delivery target")
