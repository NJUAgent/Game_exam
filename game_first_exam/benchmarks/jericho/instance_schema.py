"""Frozen Jericho configuration; no native imports needed for preflight or grading."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "jericho"
FIELDS = {"engine_versions", "rom", "rom_sha256", "initial_score", "max_score"}
METRICS = {"normalized_score"}
PROFILES = {"parser-feedback-v1"}
REDUCERS = {("family_macro", "1.0.0")}
STORIES = {
    "detective": ("detective.z5", "f6b0b9b5f4ff8890ab481b11e63ea18350b43640c88a9b8c23d6a2b269f9a040", 10, 360),
    "temple": ("temple.z5", "7378f6ce08153beb2f75b05054b70c4c4589a34c4f6f6295349115359dfb326f", 0, 35),
    "spiritwrak": ("spirit.z5", "258199e5fb7b494d3c6e60cc4fbe466b08f729e90a06753db49f4af7bfdca2d5", 0, 250),
}


def validate(value):
    validate_engine_versions(value["engine_versions"], {"jericho": "4.0.0", "numpy": "1.26.4"})
    family = value["family"]
    story = (value["rom"], value["rom_sha256"], value["initial_score"], value["max_score"])
    if (story != STORIES.get(family) or any(type(x) is not int for x in story[2:])
            or value["seed"] != 0 or value["env_id"] != f"Jericho-{family}-4.0.0"):
        raise ValueError("unexpected Jericho story, seed or score range")
    if value["max_steps"] is not None or value["capabilities"] != {
        "images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False,
    }:
        raise ValueError("expected Jericho parser commands without a step cap")
    if value["metric_spec"]["success_label"] != "game_won":
        raise ValueError("expected native game_won success label")
