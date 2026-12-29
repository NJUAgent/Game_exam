"""Frozen Untrusted campaign rooms and their JavaScript edit regions."""
from config_schema import validate_engine_versions

BENCHMARK = "untrusted"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions"}
METRICS = {"puzzle_score"}
PROFILES = {"native-board-edit-region-js-v2", "native-rule-edit-js-v2", "native-dynamic-edit-js-v2"}
REDUCERS = {("family_macro", "1.0.0")}
REVISION = "ab4a8ed28058a3f4b53cc48972b756ef9c97e862"
VERSIONS = {"untrusted": f"0.0.0-git.{REVISION}", "playwright": "1.64.1"}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
MAX_STEPS = 256
DYNAMIC_STEPS = 512
# Native campaign index (None for a bonus room), relative level path, seed.
SETUPS = {
    "robot-nav": (12, "12_robotNav.jsx", 12),
    "robot-maze": (13, "13_robotMaze.jsx", 26),
    "crisps-contest": (14, "14_crispsContest.jsx", 14),
    "three-keys": (None, "bonus/threeKeys.jsx", 31),
    "pointers": (17, "17_pointers.jsx", 39),
    "lasers": (16, "16_lasers.jsx", 18),
    "labryinth": (None, "bonus/labryinth.jsx", 71),
    "trapped": (None, "bonus/trapped.jsx", 73),
    "soccer": (None, "bonus/soccer.jsx", 79),
}
DYNAMIC = {"labryinth", "trapped", "soccer"}
ADVANCED = {"three-keys", "pointers", "lasers"} | DYNAMIC


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    family = value["family"]
    if (family not in SETUPS or value["seed"] != SETUPS[family][2]
            or value["env_id"] != f"Untrusted-{family}-{REVISION[:12]}"):
        raise ValueError("invalid frozen Untrusted room")
    if family in DYNAMIC:
        profile = "native-dynamic-edit-js-v2"
    else:
        profile = "native-rule-edit-js-v2" if family in ADVANCED else "native-board-edit-region-js-v2"
    if (value["max_steps"] != (DYNAMIC_STEPS if family in DYNAMIC else MAX_STEPS)
            or value["capabilities"] != CAPABILITIES
            or value["observation_profile"] != profile
            or value["metric_spec"]["success_label"] != "native_exit"):
        raise ValueError("invalid Untrusted interaction profile")
