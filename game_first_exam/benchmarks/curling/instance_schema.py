BENCHMARK = "curling"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"native-state-v1"}
METRICS = {"medal_score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "button": (0, 12),
    "guard": (0, 8),
    "corners": (0, 6),
    "traffic": (0, 4),
    "removal": (0, 2),
    "angles": (0, 2),
    "freezes": (0, 2),
    "peels": (0, 2),
    "rolls": (0, 2),
    "final": (0, 2),
}


def validate(value):
    if value["early_stop_policy"] != "drills_resolved":
        raise ValueError("Unexpected evaluation stop rule")
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "medal_score", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
