BENCHMARK = "minigolfmania"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "bend": (42, 240),
    "windmill": (42, 280),
    "carousel": (42, 240),
    "leap": (42, 240),
    "pinball": (42, 280),
    "cliff": (42, 280),
    "cove": (42, 240),
    "slalom": (42, 280),
    "finale": (42, 320),
}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "score", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
