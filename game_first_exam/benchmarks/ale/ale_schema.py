"""Frozen settings shared by the ALE standard tasks."""
import hashlib
import json

from config_schema import validate_engine_versions

SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "mode", "difficulty", "target", "opening", "evaluation"}
METRICS = {"normalized_score"}
EXTRA_AGENT_SERVICES = ("worker1", "worker2", "worker3")
EVALUATION = "best-of-three/2.0"
PROFILES = {"ale-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}
ENGINE_VERSIONS = {"ale-py": "0.12.1", "gymnasium": "1.2.3"}


def validate_flavor(instance, env_id, tasks, actions):
    validate_engine_versions(instance["engine_versions"], ENGINE_VERSIONS)
    if instance["env_id"] != env_id or instance["family"] not in tasks:
        raise ValueError("unknown ALE game or task family")
    if instance["evaluation"] != EVALUATION:
        raise ValueError("unexpected ALE evaluation")
    keys = ("mode", "difficulty", "target", "seed")
    *settings, start_hash = tasks[instance["family"]]
    if any(type(instance[key]) is not int for key in keys) or tuple(
        instance[key] for key in keys
    ) != tuple(settings):
        raise ValueError("ALE mode, difficulty, target or seed differs from frozen task")
    opening = instance["opening"]
    if not isinstance(opening, list) or any(
        not isinstance(run, list) or len(run) != 2 or type(run[0]) is not int
        or not 1 <= run[0] <= 3000 or not isinstance(run[1], str) or run[1] not in actions
        for run in opening
    ) or sum(count for count, _ in opening) > 3000:
        raise ValueError("invalid ALE opening")
    start = json.dumps([opening, instance["initial_state_sha256"]], separators=(",", ":")).encode()
    if hashlib.sha256(start).hexdigest() != start_hash:
        raise ValueError("ALE opening or initial fingerprint differs from frozen task")
    if type(instance["max_steps"]) is not int or instance["max_steps"] != 3000:
        raise ValueError("ALE tasks require the common 3000-action cap")
    if instance["capabilities"] != {"images": True, "action_mode": "enum", "timing": "action-stepped",
                                    "native_truncation": True}:
        raise ValueError("incorrect ALE capabilities")
    if instance["metric_spec"]["success_label"] != "target_reached":
        raise ValueError("incorrect ALE success label")
