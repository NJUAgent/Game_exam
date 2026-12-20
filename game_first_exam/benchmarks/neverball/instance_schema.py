BENCHMARK = "neverball"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'goals': (42, 270), 'easy': (42, 541), 'peasy': (42, 721), 'hole': (42, 270), 'corners': (42, 360), 'four': (42, 541), 'greed': (42, 541), 'slalom': (42, 360), 'zigzag': (42, 360), 'ring': (42, 541)}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "score", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
