from config_schema import validate_engine_versions

BENCHMARK = "backgammon"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "game_parameters", "seat", "opponent_strength"}
METRICS = {"normalized_score"}
PROFILES = {"native-board-v1"}
REDUCERS = {("family_macro", "1.0.0")}
PROFILES_BY_FAMILY = {
    "opening": ({"hyper_backgammon": False}, 0, 3, 1500),
    "classic": ({"hyper_backgammon": False}, 1, 6, 1500),
    "search": ({"hyper_backgammon": False}, 0, 8, 1500),
}


def validate(instance):
    validate_engine_versions(instance["engine_versions"], {"open-spiel": "2.0.2"})
    if instance["env_id"] != "backgammon" or instance["metric_spec"]["success_label"] != "native_win":
        raise ValueError("unsupported Backgammon environment or metric")
    if instance["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                    "native_truncation": False}:
        raise ValueError("unsupported OpenSpiel capabilities")
    params = instance["game_parameters"]
    if not isinstance(params, dict) or type(params.get("hyper_backgammon")) is not bool:
        raise ValueError("hyper_backgammon must be boolean")
    frozen = (params, instance["seat"], instance["opponent_strength"], instance["max_steps"])
    if (any(type(item) is not int for item in frozen[1:])
            or frozen != PROFILES_BY_FAMILY.get(instance["family"])):
        raise ValueError("unsupported Backgammon task profile")
