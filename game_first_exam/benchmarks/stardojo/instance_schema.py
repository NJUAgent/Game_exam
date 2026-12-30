"""Frozen StarDojo-Lite instances, shared by preflight, sim and verifier."""

import hashlib
import json
from pathlib import Path

from config_schema import validate_engine_versions

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "stardojo"
FIELDS = {"engine_commit", "engine_versions", "difficulty"}
METRICS = {"success"}
OBSERVATION_PROFILE = "local-rgb-v3"
LEGACY_PROFILES = {"local-rgb-v1", "local-rgb-v2"}
PROFILES = LEGACY_PROFILES | {OBSERVATION_PROFILE}
REDUCERS = {("family_macro", "1.0.0")}
ENGINE_COMMIT = "e251401cf1e84ba07cbfa08283a7aba52290e578"
VERSIONS = {"stardew-valley": "1.6.15.24356", "smapi": "4.5.2", "stardojomod": "1.0.1"}
LEGACY_VERSIONS = {**VERSIONS, "stardojomod": "1.0.0"}
LIMITS = {"easy": 30, "medium": 50, "hard": 200}
CAPABILITIES = {"images": True, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
METRIC_SPEC = {"primary": "success", "reducer": "family_macro", "reducer_version": "1.0.0",
               "success_label": "native_task_completed"}
CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))


def initial_binding(entry, versions=VERSIONS):
    """Bind the frozen save bytes, task initialization, and build identity."""
    recipe = {"task": entry, "engine_commit": ENGINE_COMMIT, "engine_versions": versions}
    return hashlib.sha256(json.dumps(recipe, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate(instance):
    versions = LEGACY_VERSIONS if instance["observation_profile"] in LEGACY_PROFILES else VERSIONS
    validate_engine_versions(instance["engine_versions"], versions)
    entry = CATALOG.get(instance["env_id"])
    if entry is None:
        raise ValueError("unknown StarDojo-Lite task")
    if (instance["engine_commit"] != ENGINE_COMMIT or instance["seed"] != 0
            or instance["family"] != entry["family"] or instance["difficulty"] != entry["difficulty"]
            or instance["max_steps"] != LIMITS[entry["difficulty"]]
            or instance["initial_state_sha256"] != initial_binding(entry, versions)
            or instance["capabilities"] != CAPABILITIES or instance["metric_spec"] != METRIC_SPEC):
        raise ValueError("instance differs from the frozen StarDojo-Lite task")
