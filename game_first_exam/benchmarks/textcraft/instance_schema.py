"""Frozen 1v1 matches. Each opponent plays on both maps."""

BENCHMARK = "textcraft"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_version", "opponent", "player_id"}
PROFILES = {"native-text-fog-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(value):
    if value["family"] not in ("rush", "defensive") or value["opponent"] != value["family"]:
        raise ValueError("Unknown TextCraft opponent")
    if value["env_id"] not in ("simple_2p", "bottleneck_2p"):
        raise ValueError("Unknown TextCraft map")
    expected = {
        "seed": 42, "player_id": 1, "max_steps": 500, "engine_version": "1.3.2",
        "adapter_version": "1.0.0",
        "capabilities": {"images": False, "action_mode": "text", "timing": "action-stepped",
                         "native_truncation": False},
        "metric_spec": {"primary": "win", "reducer": "family_macro",
                        "reducer_version": "1.0.0", "success_label": "native_win"},
    }
    for key, frozen in expected.items():
        if value[key] != frozen or type(value[key]) is not type(frozen):
            raise ValueError(f"Unsupported TextCraft {key}")
