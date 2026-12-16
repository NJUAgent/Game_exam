BENCHMARK = "pingus"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"fraction_rescued"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'tunnel': (42, 45), 'slope': (42, 48), 'cliff': (42, 54), 'arches': (42, 56), 'viaduct': (42, 62), 'panic': (42, 74), 'winter': (42, 110)}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "fraction_rescued", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
