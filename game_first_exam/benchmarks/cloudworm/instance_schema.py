BENCHMARK = "cloudworm"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'room01': (42, 20), 'room02': (42, 20), 'room03': (42, 19), 'room07': (42, 18), 'room13': (42, 17), 'room17': (42, 30), 'room12': (42, 26), 'room06': (42, 22), 'room16': (42, 18), 'room11': (42, 19), 'room19': (42, 29), 'room14': (42, 28), 'room09': (42, 15), 'room21': (42, 18), 'room04': (42, 16), 'room15': (42, 22), 'room10': (42, 24), 'room05': (42, 17), 'room18': (42, 26), 'room08': (42, 22), 'room20': (42, 21)}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "win", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
