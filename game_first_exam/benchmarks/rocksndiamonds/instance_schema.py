BENCHMARK = "rocksndiamonds"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {
    "quarry": (42, 220),
    "mine020": (42, 265),
    "cavern": (42, 220),
    "mine060": (42, 225),
    "mine080": (42, 220),
    "mine005": (42, 140),
    "mine025": (42, 110),
    "mine045": (42, 110),
    "mine065": (42, 110),
    "mine085": (42, 125),
    "mine004": (42, 115),
    "mine014": (42, 95),
    "mine009": (42, 65),
    "mine021": (42, 410),
    "mine002": (42, 470),
    "mine022": (42, 315),
    "mine062": (42, 290),
    "mine006": (42, 275),
    "labyrinth": (42, 216),
}

def level_number(family):
    if family not in SCENARIOS:
        raise ValueError("Unknown cave")
    if family.startswith("mine"):
        return int(family[4:])
    return {"quarry": 0, "cavern": 40, "labyrinth": 42}[family]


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
