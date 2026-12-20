BENCHMARK = "shuttledeck"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'tenadu': (42, 23), 'nurosto': (42, 25), 'worlax': (42, 27), 'mektrov': (42, 29), 'cytoxia': (42, 31), 'broggendor': (42, 33), 'voitec': (42, 35), 'helion': (42, 37), 'earth': (42, 39), 'yonzi': (42, 41), 'streva': (42, 43), 'lumatorr': (42, 45), 'desela': (42, 47), 'korva': (42, 49)}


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
