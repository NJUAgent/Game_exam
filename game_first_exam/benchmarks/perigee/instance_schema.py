"""Freeze the native layouts and Game Exam's launch limits."""

from config_schema import validate_engine_versions

BENCHMARK = "perigee"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions"}
METRICS = {"proximity_score"}
PROFILES = {"native-single-shot-v1"}
REDUCERS = {("family_macro", "1.0.0")}
REVISION = "abfb5f5331faa66c83579ab3d7b75126ba440518"
VERSIONS = {"perigee": f"0.1.0-git.{REVISION}", "node": "22.23.2"}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": True}
TICKS = 7200
PREVIEWS = 32
SHOTS = 1
MAX_COMMANDS = PREVIEWS + SHOTS
# Maximum launch speed, preview coordinate grid, native goal radius.
CHALLENGES = {"single-slingshot": (131, 2, 16), "twin-well-balance": (116.4, 6, 18),
              "threading-pass": (91, 8, 16)}
PARS = {"single-slingshot": 2, "twin-well-balance": 2, "threading-pass": 3}
OUTCOMES = {"Goal reached", "Crashed", "Missed"}


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    family = value["family"]
    if (family not in CHALLENGES or value["seed"] != 0
            or value["env_id"] != f"Perigee-{family}-{REVISION[:12]}"):
        raise ValueError("invalid frozen Perigee layout")
    if (value["max_steps"] != MAX_COMMANDS or value["capabilities"] != CAPABILITIES
            or value["metric_spec"]["success_label"] != "goal_reached"):
        raise ValueError("invalid Perigee submission profile")
