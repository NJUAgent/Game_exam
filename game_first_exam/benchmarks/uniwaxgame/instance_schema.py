BENCHMARK = "uniwaxgame"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-card-choice-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'arch': (42, 12), 'channel': (42, 24), 'delta': (42, 14), 'islet': (42, 21), 'mist': (42, 13), 'reef': (42, 22), 'seal': (42, 13), 'strait': (42, 22)}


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
