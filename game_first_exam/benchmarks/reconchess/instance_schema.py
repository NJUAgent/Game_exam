"""Frozen profile for local Reconnaissance Blind Chess."""
from config_schema import validate_engine_versions

BENCHMARK = "reconchess"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"color", "engine_versions"}
METRICS = {"success"}
PROFILES = {"native-player-feedback-v1"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
ENGINE_VERSIONS = {"reconchess": "1.6.9", "chess": "1.11.2"}
SUCCESS_LABEL = "native_win"


def validate(value):
    if value["env_id"] != "ReconChess-LocalGame-v1" or value["family"] not in {
            "seek", "shield", "belief"}:
        raise ValueError("unsupported ReconChess scenario")
    if value["seed"] not in (4093, 4241, 4441) or value["max_steps"] != 240:
        raise ValueError("unsupported ReconChess scenario")
    if value["color"] not in ("white", "black"):
        raise ValueError("expected white or black")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != SUCCESS_LABEL:
        raise ValueError("unsupported ReconChess capabilities or success semantics")
    validate_engine_versions(value["engine_versions"], ENGINE_VERSIONS)
