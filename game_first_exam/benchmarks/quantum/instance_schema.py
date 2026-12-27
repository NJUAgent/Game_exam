BENCHMARK = "quantum"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"native-state-v1"}
METRICS = {"fraction_cleared"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "primer": (42, 42),
    "branch": (42, 56),
    "phases": (42, 84),
    "cascade": (42, 88),
    "routing": (42, 80),
    "precision": (42, 100),
    "resonance": (42, 105),
    "coupled": (42, 132),
}


def validate(value):
    if value["early_stop_policy"] != "boards_cleared":
        raise ValueError("Unexpected evaluation stop rule")
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "fraction_cleared", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
