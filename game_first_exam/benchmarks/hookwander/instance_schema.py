"""Wander uses the native camera and relative mouse input on a fixed course."""

BENCHMARK = "hookwander"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"wander-rgb-v1"}
METRICS = {"checkpoint_share"}
REDUCERS = {("family_macro", "1.0.0")}
LIMITS = {
    "ledge": 36, "ravine": 48, "needle": 42, "viaduct": 48, "archipelago": 72,
    "updraft": 120, "spire": 140, "staircase": 84, "relay": 112, "runway": 240,
    "summit": 256, "vault": 320,
}


def validate(value):
    family = value["family"]
    if family not in LIMITS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown traversal")
    if value["seed"] != 42 or value["max_steps"] != LIMITS[family]:
        raise ValueError("Unexpected course seed or action budget")
    if value["early_stop_policy"] != "ordered-crystals-v1":
        raise ValueError("Unknown finish policy")
    if value["capabilities"] != {"images": True, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected input or clock")
    if value["metric_spec"] != {"primary": "checkpoint_share", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
