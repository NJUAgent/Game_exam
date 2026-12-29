from config_schema import validate_engine_versions

BENCHMARK = "oware"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "game_parameters", "seat", "opponent_strength"}
METRICS = {"normalized_score"}
PROFILES = {"native-board-v1"}
REDUCERS = {("family_macro", "1.0.0")}
PROFILES_BY_FAMILY = {
    "compact": ({"num_houses_per_player": 4, "num_seeds_per_house": 3}, 1, 4, 1000),
    "standard": ({"num_houses_per_player": 6, "num_seeds_per_house": 4}, 1, 9, 1000),
    "search": ({"num_houses_per_player": 6, "num_seeds_per_house": 4}, 1, 10, 1000),
}


def validate(instance):
    validate_engine_versions(instance["engine_versions"], {"open-spiel": "2.0.2"})
    if instance["env_id"] != "oware" or instance["metric_spec"]["success_label"] != "native_win":
        raise ValueError("unsupported Oware environment or metric")
    if instance["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                    "native_truncation": False}:
        raise ValueError("unsupported OpenSpiel capabilities")
    params = instance["game_parameters"]
    if not isinstance(params, dict) or any(type(value) is not int for value in params.values()):
        raise ValueError("Oware parameters must be integers")
    frozen = (params, instance["seat"], instance["opponent_strength"], instance["max_steps"])
    if (any(type(item) is not int for item in frozen[1:])
            or frozen != PROFILES_BY_FAMILY.get(instance["family"])):
        raise ValueError("unsupported Oware task profile")
