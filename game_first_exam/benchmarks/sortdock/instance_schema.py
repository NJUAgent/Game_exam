"""Frozen browser sessions for the original Backorder Storehouse levels."""

FAMILIES = (
    "inbound", "parcel", "queue", "customs", "freight", "transfer",
    "rush", "terminal", "warehouse", "nightshift", "airbridge", "lastcall",
)

BENCHMARK = "sortdock"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"warehouse-rgb-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(value):
    family = value["family"]
    if family not in FAMILIES or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown warehouse")
    if value["seed"] != 46 * (1 + FAMILIES.index(family)) or value["max_steps"] != 1875:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": True, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "win", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
