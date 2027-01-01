"""Trusted options for the initial MESSENGER Stage 3 profile."""
from config_schema import validate_engine_versions

BENCHMARK = "messenger"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"source_commits", "engine_versions", "schedule"}
METRICS = {"success", "native_return", "exam_score"}
OBSERVATION_PROFILE = "stage3-native-grid-manual-v1"
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "enum", "timing": "action-stepped", "native_truncation": False}
ENGINE_VERSIONS = {"gym": "0.23.1", "numpy": "1.26.4", "pygame": "2.6.1"}
SOURCE_COMMITS = {
    "messenger": "8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a",
    "py-vgdl": "fd1198c93efd27cb465c7f0b05e07a6e9cda8cea",
}
SPLITS = {"msgr-val-v3": "val", "msgr-test-v3": "test"}
SUCCESS_LABEL = "native_message_delivered"


PROGRAM_STATE_SHA256 = "a0be958d47402c91b4551dad99a4f70c070b60cfcd8ae6a95c63f62b51966061"
PROGRAM_PROFILE = "controller-grid-manual-v1"
PROFILES = {OBSERVATION_PROFILE, PROGRAM_PROFILE}
PROGRAM_METRIC = {"primary": "exam_score", "reducer": "family_macro", "reducer_version": "1.0.0",
                  "success_label": "all_messages_delivered"}
PROGRAM_VERSIONS = {**ENGINE_VERSIONS, "numpy": "1.23.5"}
PROGRAM_ENV = "messenger/python-controller"


def validate_program(value):
    if (value["env_id"] != PROGRAM_ENV or value["seed"] != 75001 or value["max_steps"] != 60
            or value["observation_profile"] != PROGRAM_PROFILE or value["source_commits"] != SOURCE_COMMITS
            or value["metric_spec"] != PROGRAM_METRIC or value["capabilities"] != CAPABILITIES
            or schedule_hash(value) != PROGRAM_STATE_SHA256):
        raise ValueError("Unexpected MESSENGER controller exam")
    validate_engine_versions(value["engine_versions"], PROGRAM_VERSIONS)
    if value["initial_state_sha256"] != PROGRAM_STATE_SHA256:
        raise ValueError("Controller exam schedule does not match its initial fingerprint")


def schedule_hash(instance):
    import hashlib
    import json
    fields = ("env_id", "seed", "source_commits", "engine_versions", "schedule")
    state = {name: instance[name] for name in fields}
    return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate(value):
    if value["family"] == "program":
        return validate_program(value)
    if value["schedule"] is not None or value["observation_profile"] != OBSERVATION_PROFILE:
        raise ValueError("Unexpected interactive profile")
    if value["family"] != "stage3" or value["env_id"] not in SPLITS:
        raise ValueError("expected a native MESSENGER Stage 3 validation or test environment")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != SUCCESS_LABEL:
        raise ValueError("unsupported MESSENGER observation or success semantics")
    if value["source_commits"] != SOURCE_COMMITS:
        raise ValueError("MESSENGER source revisions must match the pinned checkouts")
    validate_engine_versions(value["engine_versions"], ENGINE_VERSIONS)
