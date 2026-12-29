"""The hour-long campaign has its own metric and reporting group."""
import hashlib
import json

from config_schema import validate_engine_versions

BENCHMARK = "katomic-campaign"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"level", "engine_versions", "opening_hashes"}
METRICS = {"campaign_score"}
PROFILES = {"campaign-board-symbols-v1"}
REDUCERS = {("family_macro", "1.0.0")}
COUNT = 83
SECONDS = 3600
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate(value):
    validate_engine_versions(value["engine_versions"], {"katomic": "22.12.3"})
    if (value["family"] != "campaign" or value["env_id"] != "KAtomic-22.12.3-Original83-60min"
            or value["seed"] != 0 or type(value["level"]) is not int or value["level"] != 1
            or value["max_steps"] is not None or value["capabilities"] != CAPABILITIES
            or value["metric_spec"]["success_label"] != "all_levels_solved"
            or value["initial_state_sha256"] != "b86609d48fd1dff4f87b185c824138d89be93eb53c1c0490d5a553e0bb498ea0"
            or digest(value["opening_hashes"]) != "6d9903dff37b151c478be854186409b3ff91a7ee323974e2d511194c0760ed0c"):
        raise ValueError("invalid KAtomic campaign settings or level set")
