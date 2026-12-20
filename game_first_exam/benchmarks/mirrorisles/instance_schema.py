BENCHMARK = "mirrorisles"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "isle01": (42, 35),
    "isle02": (42, 55),
    "isle03": (42, 170),
    "isle04": (42, 50),
    "isle05": (42, 110),
    "isle06": (42, 100),
    "isle07": (42, 65),
    "isle08": (42, 105),
    "isle09": (42, 75),
    "isle10": (42, 95),
    "isle11": (42, 40),
    "isle12": (42, 45),
    "isle13": (42, 65),
    "isle14": (42, 40),
    "isle15": (42, 120),
    "isle16": (42, 50),
    "isle17": (42, 65),
    "isle18": (42, 125),
    "isle19": (42, 65),
    "isle20": (42, 80),
    "isle21": (42, 130),
    "isle22": (42, 80),
    "lagoon": (42, 40),
    "causeway": (42, 85),
    "foundry": (42, 74),
}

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
