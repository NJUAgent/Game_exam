BENCHMARK = "hillclimb"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"checkpoints"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'meadow': (1, 43), 'bank': (4, 65), 'saddle': (3, 95), 'ravine': (6, 120), 'crests': (7, 158), 'traverse': (12, 193), 'hills': (14, 248), 'ridge': (18, 288), 'endurance': (21, 350)}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": True}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "checkpoints", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
