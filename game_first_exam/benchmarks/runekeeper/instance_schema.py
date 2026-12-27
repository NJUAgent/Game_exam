BENCHMARK = "runekeeper"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"native-rgb-strokes-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "spark": (42, 13),
    "glyph": (43, 12),
    "chain": (44, 14),
    "orbit": (45, 17),
    "wave": (53, 13),
    "stone": (47, 15),
    "ripple": (48, 13),
    "ward": (49, 19),
    "citadel": (100, 15),
    "sentinel": (112, 24),
}


def validate(value):
    if value["early_stop_policy"] != "score_and_health":
        raise ValueError("Unexpected evaluation stop rule")
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": True, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "win", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
