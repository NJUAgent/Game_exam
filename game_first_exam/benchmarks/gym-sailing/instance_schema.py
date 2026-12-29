"""Frozen scenarios, action profiles, and scoring."""

from config_schema import validate_engine_versions

BENCHMARK = "gym-sailing"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions"}
METRICS = {"sailing_score"}
PROFILES = {"native-navigation-v1"}
REDUCERS = {("family_macro", "1.0.0")}
VERSIONS = {"gym-sailing": "0.2.1", "gymnasium": "1.1.1", "numpy": "1.26.4", "pygame": "2.6.1"}
TARGET_RADIUS = 2.1
COURSE_RADIUS = 50
NATIVE_LIMIT = 3000
# Each entry is (native environment, seed, public action cap).
SCENARIOS = {
    "beam-start": ("Sailboat-v0", 33, 1130),
    "downwind-turn": ("Sailboat-v0", 21, 980),
    "discrete-tack": ("SailboatDiscrete-v0", 12, 1140),
}
# Distances at the frozen reset, in metres.
START_DISTANCE = {
    "beam-start": 40.31499550292118,
    "downwind-turn": 41.00560563240464,
    "discrete-tack": 40.59361200775761,
}


def capabilities(env_id):
    return {"images": False, "action_mode": "enum" if env_id == "SailboatDiscrete-v0" else "text",
            "timing": "action-stepped", "native_truncation": True}


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    scenario = value["env_id"], value["seed"], value["max_steps"]
    if scenario != SCENARIOS.get(value["family"]):
        raise ValueError("invalid frozen sailing scenario")
    if (value["capabilities"] != capabilities(value["env_id"])
            or value["metric_spec"]["success_label"] != "target_reached"):
        raise ValueError("invalid sailing task profile")
