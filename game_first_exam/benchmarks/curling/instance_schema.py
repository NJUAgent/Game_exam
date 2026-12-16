BENCHMARK = "curling"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"medal_score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "button": (0, 36),
    "guard": (0, 32),
    "corners": (0, 30),
    "traffic": (0, 28),
    "removal": (0, 26),
    "angles": (0, 24),
    "freezes": (0, 22),
    "peels": (0, 20),
    "rolls": (0, 18),
    "final": (0, 16),
}


def validate(value):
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
