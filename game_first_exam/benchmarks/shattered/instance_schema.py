BENCHMARK = "shattered"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"early_stop_policy"}
PROFILES = {"native-state-v1"}
METRICS = {"expedition_score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'drain': (42, 31), 'reservoir': (11, 39), 'stockade': (42, 35), 'cells': (42, 49), 'ruins': (84, 54), 'caverns': (173, 73)}


def validate(value):
    if value["early_stop_policy"] != "scouting_exit":
        raise ValueError("Unexpected evaluation stop rule")
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "expedition_score", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
