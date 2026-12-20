BENCHMARK = "robotcoder"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'parcel': (42, 16), 'pair': (42, 11), 'stairs': (42, 9), 'rows': (42, 39), 'shelves': (42, 31), 'cluster': (42, 31), 'square': (42, 24), 'circuit': (42, 40), 'tower': (42, 61), 'fullsquare': (42, 51), 'corridor': (42, 75), 'race': (42, 81), 'detour': (42, 112), 'spiral': (42, 106), 'loop': (42, 80), 'clock': (42, 52), 'crazy': (42, 247)}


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
