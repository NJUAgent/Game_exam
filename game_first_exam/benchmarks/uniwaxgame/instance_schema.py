BENCHMARK = "uniwaxgame"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"fixed-inventory-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'islet': (42, 14), 'delta': (42, 14), 'seal': (42, 13), 'arch': (42, 12), 'reef': (42, 11), 'mist': (42, 12), 'channel': (42, 13), 'strait': (42, 20)}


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
