BENCHMARK = "mission404"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"recovery"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "dive": (44, 65),
    "inlet": (33, 85),
    "shoals": (23, 95),
    "reef": (61, 100),
    "cavern": (747, 110),
    "trench": (90, 120),
    "vent": (66, 130),
    "wreck": (9, 145),
    "abyss": (459, 155),
    "vault": (968, 160),
}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "recovery", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
