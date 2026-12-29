"""Frozen native Tessel setups."""
from config_schema import validate_engine_versions

BENCHMARK = "tessel"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions"}
METRICS = {"native_points"}
PROFILES = {"native-visible-rack-v2"}
REDUCERS = {("family_macro", "1.0.0")}
REVISION = "c72b1f879a1861ce427b369f9bcffc69c091f137"
VERSIONS = {"tessel": f"1.0.24-git.{REVISION}", "node": "24.24.0"}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
MAX_COMMANDS = 100
# Native atlas, palette, seed, initial rack + queue size.
SETUPS = {
    "square-regions": ("square", "wong4", 103, 69),
    "hexagon-regions": ("hexagon", "wong5", 211, 81),
    "penrose-regions": ("penrose", "wong3", 331, 80),
}


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    family = value["family"]
    if (family not in SETUPS or value["seed"] != SETUPS[family][2]
            or value["env_id"] != f"Tessel-{family}-{REVISION[:12]}"):
        raise ValueError("invalid frozen Tessel setup")
    if (value["max_steps"] != MAX_COMMANDS or value["capabilities"] != CAPABILITIES
            or value["metric_spec"]["success_label"] != "deck_exhausted"):
        raise ValueError("invalid Tessel interaction profile")
