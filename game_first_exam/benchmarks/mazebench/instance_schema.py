"""Frozen connected world, independent of the Python/Node bridge."""
BENCHMARK = "mazebench"
SCHEMA_VERSION = "1.0.0"
SOURCE_COMMIT = "aad6806136751cd44843dd27245bc12d83842f20"
FIELDS = {"source_commit", "start_room", "native_action_limit"}
PROFILES = {"ascii-v1"}
METRICS = {"gems_collected"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
ROOMS = 256
GEMS = 100


def validate(value):
    if (value["env_id"], value["family"], value["start_room"], value["source_commit"]) != (
        "MazeBench-v1", "connected-world", "HxI", SOURCE_COMMIT
    ):
        raise ValueError("expected the pinned MazeBench world at HxI")
    if value["seed"] != 0 or value["max_steps"] is not None or value["native_action_limit"] is not None:
        raise ValueError("unexpected fixed world or action budget")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != "all_gems":
        raise ValueError("unexpected MazeBench capabilities or objective")
