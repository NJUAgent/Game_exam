"""Frozen upstream challenges and their public limits."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "elevator-saga"
FIELDS = {"engine_versions", "challenge"}
METRICS = {"dispatch_score"}
PROFILES = {"dispatch-panel-v1"}
REDUCERS = {("family_macro", "1.0.0")}

# Native challenge, floor count, elevator count, target, limit metric, limit.
CHALLENGES = {
    "throughput": (5, 6, 4, 100, "simulated_seconds", 68),
    "high-rise": (17, 21, 5, 110, "simulated_seconds", 80),
    "wait-budget": (15, 8, 6, 120, "max_wait_s", 14),
    "dense-traffic": (13, 9, 5, 100, "max_wait_s", 15),
}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
MAX_STEPS = 600


SEEDS = {"throughput": 42, "high-rise": 42, "wait-budget": 7, "dense-traffic": 7}


def validate(value):
    validate_engine_versions(value["engine_versions"], {"elevator_saga": "1.6.5"})
    profile = CHALLENGES.get(value["family"])
    if value["seed"] != SEEDS.get(value["family"]):
        raise ValueError("wrong passenger seed")
    if profile is None or type(value["challenge"]) is not int or profile[0] != value["challenge"]:
        raise ValueError("unknown family or wrong native challenge")
    if value["env_id"] != f"ElevatorSaga-Challenge{profile[0]}-v1.6.5" or value["max_steps"] != MAX_STEPS:
        raise ValueError("unexpected Elevator Saga environment or step budget")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != "challenge_won":
        raise ValueError("unexpected Elevator Saga capabilities or success label")
