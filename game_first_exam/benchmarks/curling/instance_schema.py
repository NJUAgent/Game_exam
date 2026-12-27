BENCHMARK = "curling"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"native-state-v1"}
METRICS = {"medal_score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "button": (0, 384),
    "guard": (0, 256),
    "corners": (0, 192),
    "traffic": (0, 128),
    "removal": (0, 64),
    "angles": (0, 64),
    "freezes": (0, 64),
    "peels": (0, 64),
    "rolls": (0, 64),
    "final": (0, 64),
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
