from config_schema import validate_engine_versions

BENCHMARK = "dots-and-boxes"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "game_parameters", "seat", "opponent_strength"}
METRICS = {"normalized_score"}
PROFILES = {"native-board-v1"}
REDUCERS = {("family_macro", "1.0.0")}
PROFILES_BY_FAMILY = {
    "small": ({"num_rows": 2, "num_cols": 3}, 1, 13, 17),
    "rectangle": ({"num_rows": 2, "num_cols": 4}, 1, 6, 22),
    "square": ({"num_rows": 3, "num_cols": 3}, 1, 7, 24),
}


def validate(instance):
    validate_engine_versions(instance["engine_versions"], {"open-spiel": "2.0.2"})
    if instance["env_id"] != "dots_and_boxes" or instance["metric_spec"]["success_label"] != "native_win":
        raise ValueError("unsupported Dots and Boxes environment or metric")
    if instance["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                    "native_truncation": False}:
        raise ValueError("unsupported OpenSpiel capabilities")
    params = instance["game_parameters"]
    if not isinstance(params, dict) or any(type(value) is not int for value in params.values()):
        raise ValueError("Dots and Boxes parameters must be integers")
    frozen = (params, instance["seat"], instance["opponent_strength"], instance["max_steps"])
    if (any(type(item) is not int for item in frozen[1:])
            or frozen != PROFILES_BY_FAMILY.get(instance["family"])):
        raise ValueError("unsupported Dots and Boxes task profile")
