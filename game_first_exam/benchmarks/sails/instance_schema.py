BENCHMARK = "sails"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "dock": (42, 45),
    "wharf": (43, 60),
    "bay": (44, 75),
    "cape": (45, 90),
    "coast": (46, 110),
    "harbors": (47, 130),
    "circuit": (48, 180),
    "passage": (49, 220),
    "fleet": (50, 330),
    "convoy": (51, 500),
    "charter": (52, 650),
    "admiral": (53, 900),
}


def validate(value):
    if value["early_stop_policy"] != "trading_objective":
        raise ValueError("Unexpected evaluation stop rule")
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "win", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
