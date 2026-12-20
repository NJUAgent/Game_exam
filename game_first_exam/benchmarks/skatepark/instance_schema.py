BENCHMARK = "skatepark"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"performance"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'kickoff': (42, 38), 'medley': (42, 55), 'rotation': (42, 80), 'transfer': (42, 120), 'coastline': (42, 145)}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "performance", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
