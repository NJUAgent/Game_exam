from config_schema import validate_engine_versions

BENCHMARK = "hive"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "opponent_depth", "seat"}
METRICS = {"normalized_score"}
PROFILES = {"gamebench-board-v1"}
REDUCERS = {("family_macro", "1.0.0")}
# Fixed (seat, depth, seed) per opponent.
OPPONENTS = {"surround": (0, 1, 13), "defense": (0, 2, 11), "planning": (0, 3, 11)}


def validate(instance):
    validate_engine_versions(instance["engine_versions"], {
        "gamebench": "0.0.1.g2968355fcf3d9a0870e4ff9f53f201ca404c3415"})
    condition = (instance["seat"], instance["opponent_depth"], instance["seed"])
    if (any(type(value) is not int for value in condition) or condition != OPPONENTS.get(instance["family"])
            or instance["env_id"] != BENCHMARK or instance["max_steps"] != 250
            or instance["metric_spec"]["success_label"] != "native_win"
            or instance["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                            "native_truncation": False}):
        raise ValueError("unsupported Hive match profile")
