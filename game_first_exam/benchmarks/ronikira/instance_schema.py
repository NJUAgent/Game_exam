BENCHMARK = "ronikira"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'duet': (42, 15), 'relay': (42, 17), 'switchback': (42, 19), 'crossroads': (42, 29), 'marathon': (42, 39), 'pivot': (42, 41), 'cascade': (42, 48), 'vault': (42, 49), 'labyrinth': (42, 52), 'gauntlet': (42, 51), 'endurance': (42, 56)}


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
