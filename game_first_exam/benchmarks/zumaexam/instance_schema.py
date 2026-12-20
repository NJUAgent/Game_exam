BENCHMARK = "zumaexam"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'pair': (42, 9), 'links': (42, 10), 'focus': (42, 12), 'arc': (42, 14), 'bridge': (42, 16), 'bend': (42, 18), 'spiral': (42, 19), 'orbit': (42, 20), 'lattice': (42, 21), 'jewel': (42, 23), 'cascade': (42, 28), 'canyon': (42, 31), 'vortex': (42, 36), 'eclipse': (42, 37), 'finale': (42, 37)}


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
