"""Frozen single-city tasks. The grading container needs only the standard library."""
SCHEMA_VERSION = "1.0.0"
BENCHMARK = "hsplines"
FIELDS = {"engine_commit", "horizon_months"}
PROFILES = {"public-city-v1"}
METRICS = {"population"}
REDUCERS = {("family_macro", "1.0.0")}
TASKS = {"starter": (42, 12, 256), "waterfront": (123, 120, 1024)}


def validate(value):
    if (value["engine_commit"] != "bd2ba292f3b73721b0b09b0aab7e2671742bd90c"
            or value["env_id"] != "HallucinatingSplines-v1"
            or type(value["horizon_months"]) is not int
            or TASKS.get(value["family"]) != (value["seed"], value["horizon_months"], value["max_steps"])
            or value["capabilities"] != dict(images=False, action_mode="text", timing="action-stepped",
                                             native_truncation=False)
            or value["metric_spec"]["success_label"] != "horizon_completed"):
        raise ValueError("unsupported city instance")
