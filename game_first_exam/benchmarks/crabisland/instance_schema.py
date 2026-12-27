BENCHMARK = "crabisland"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "grove": (42, 17),
    "inlet": (44, 16),
    "dune": (45, 24),
    "tidal": (46, 30),
    "palms": (43, 35),
    "shore": (50, 39),
    "timber": (48, 45),
    "reef": (53, 48),
    "camp": (54, 51),
}


def validate(value):
    if value["early_stop_policy"] != "resource_targets":
        raise ValueError("Unexpected survival target")
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "win", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
