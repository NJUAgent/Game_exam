BENCHMARK = "missioncontrol"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"flight_score"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "firstlight": (0, 25),
    "horizon": (0, 64),
    "carrier": (0, 62),
    "apex": (0, 60),
    "bridge": (0, 62),
    "sentinel": (0, 60),
    "artemis": (0, 86),
    "eagle": (0, 84),
    "ares": (0, 65),
    "pathfinder": (0, 67),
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
    if value["metric_spec"] != {"primary": "flight_score", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
