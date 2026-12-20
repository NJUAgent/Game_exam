BENCHMARK = "dicevault"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'spark': (42, 18), 'twin': (42, 26), 'steps': (42, 31), 'gallery': (42, 34), 'inn': (42, 37), 'bridge': (42, 45), 'crossing': (42, 56), 'ruins': (42, 66), 'spring': (42, 67), 'vault': (42, 83), 'tower': (42, 92), 'summit': (42, 112), 'sanctuary': (42, 115), 'crown': (42, 130)}


def validate(value):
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
