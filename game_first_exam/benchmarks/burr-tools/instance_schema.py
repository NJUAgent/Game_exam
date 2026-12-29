"""Freeze cubic-grid assemblies and their allowed movement profiles."""
from config_schema import validate_engine_versions

BENCHMARK = "burr-tools"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "puzzle", "piece_count"}
METRICS = {"separation_score"}
TURNING_PROFILE = "cubic-turning-diagnostics-v1"
PROFILES = {"cubic-voxels-v1", TURNING_PROFILE}
REDUCERS = {("family_macro", "1.0.0")}
VERSIONS = {"burrtools": "0.8.0-git.99d0b0e"}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
MAX_STEPS = 400
PUZZLES = {
    "pelikan-burr": ("PelikanBurr", 7),
    "burr-glar": ("Burr-Glar", 13),
    "turning-disassembly": ("turning-disassembly", 3),
}


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    profile = TURNING_PROFILE if value["family"] == "turning-disassembly" else "cubic-voxels-v1"
    if (PUZZLES.get(value["family"]) != (value["puzzle"], value["piece_count"])
            or type(value["piece_count"]) is not int or value["seed"] != 0
            or value["env_id"] != f"BurrTools-{value['puzzle']}"):
        raise ValueError("invalid frozen BurrTools assembly")
    if (value["max_steps"] != MAX_STEPS or value["capabilities"] != CAPABILITIES
            or value["observation_profile"] != profile
            or value["metric_spec"]["success_label"] != "fully_separated"):
        raise ValueError("invalid BurrTools interaction or scoring profile")
