BENCHMARK = "cubecomposer"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"solution_score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'primer': (42, 40), 'stacks': (42, 56), 'paired': (42, 64), 'partition': (42, 60), 'sprint': (42, 50), 'triple': (42, 46), 'precision': (42, 38), 'minimal': (42, 32)}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "solution_score", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
