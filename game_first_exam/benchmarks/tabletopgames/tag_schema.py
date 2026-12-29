"""Common fields for the three TAG games. Each benchmark freezes its own profiles."""
from config_schema import validate_engine_versions

ENGINE = "1.0.0-tag.d2d644844e130574863af466473e6a93d52530c3"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "players", "seat", "opponent_iterations"}
METRICS = {"normalized_score"}
PROFILES = {"tag-seat-v2"}
REDUCERS = {("family_macro", "1.0.0")}
DECLARATION = SCHEMA_VERSION, FIELDS, METRICS, PROFILES, REDUCERS


def validate_profile(instance, env_id, families):
    validate_engine_versions(instance["engine_versions"], {"tabletopgames": ENGINE})
    if (instance["env_id"] != env_id or instance["metric_spec"]["success_label"] != "native_win"
            or instance["capabilities"] != {"images": False, "action_mode": "text",
                                            "timing": "action-stepped", "native_truncation": False}):
        raise ValueError("unsupported TAG environment, capability or metric")
    profile = tuple(instance[field] for field in ("players", "seat", "opponent_iterations", "max_steps", "seed"))
    if any(type(value) is not int for value in profile) or profile != families.get(instance["family"]):
        raise ValueError("unsupported TAG task profile")
