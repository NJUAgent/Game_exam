BENCHMARK = "balatro"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"progress"}
REDUCERS = {("family_macro", "1.0.0")}
# One family per deck and stake. Each family has one fixed opening.
RUNS = {
    "scarlet": (1705026, "RED", "WHITE"),
    "reserve": (1202, "CHECKERED", "WHITE"),
    "balance": (2032, "PLASMA", "WHITE"),
    "garnet": (1705026, "RED", "RED"),
    "endurance": (1202, "CHECKERED", "RED"),
    "voltage": (2032, "PLASMA", "RED"),
    "onyx": (1705026, "RED", "BLACK"),
    "pressure": (339, "CHECKERED", "BLACK"),
    "ion": (2032, "PLASMA", "BLACK"),
}
SCENARIOS = {family: (run[0], 480) for family, run in RUNS.items()}


def progress_score(cleared):
    """Incremental credit doubles every six blinds, reaching 1 at blind 24."""
    if type(cleared) is not int or not 0 <= cleared <= 24:
        raise ValueError("Invalid blind count")
    return (2 ** (cleared / 6) - 1) / 15


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "progress", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
