BENCHMARK = "swingcat"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'pocket': (42, 13), 'stairs': (42, 16), 'finish': (42, 16), 'crossing': (42, 16), 'clover': (42, 18), 'descent': (42, 22), 'hanging': (42, 23), 'terrace': (42, 22), 'cavern': (42, 21), 'orchard': (42, 22), 'summit': (42, 29), 'expedition': (42, 31), 'ravine': (42, 44), 'ridge': (42, 47)}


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
