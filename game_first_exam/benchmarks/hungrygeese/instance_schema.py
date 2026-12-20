"""One fixed season of four-player matches with separate map seeds."""
BENCHMARK = "hungrygeese"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-league-v3"}
PRIMARY = "win_rate"
METRICS = {PRIMARY}
REDUCERS = {("family_macro", "1.0.0")}
SEED = 201
TURNS = 199
TIERS = ("basic", "greedy", "space", "search")
LINEUPS = {
    "basic": ("basic", "greedy", "pressure"),
    "greedy": ("space", "search", "probe"),
    "space": ("search", "pressure", "probe"),
    "search": ("pressure", "probe", "probe"),
}
SCHEDULE = tuple(tier for tier in TIERS for _ in range(5))


def validate(value):
    if (value["family"], value["env_id"]) != ("league", "hungrygeese-league"):
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != (SEED, TURNS * len(SCHEDULE)):
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": PRIMARY, "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
