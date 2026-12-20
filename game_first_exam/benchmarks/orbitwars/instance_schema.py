BENCHMARK = "orbitwars"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'duel': (11, 180),
 'arena': (57, 180),
 'rush': (16, 60),
 'orbit': (47, 100),
 'dominance': (21, 150),
 'relay': (14, 90),
 'sectors': (33, 100),
 'supply': (30, 100),
 'hegemony': (24, 100),
 'frontier': (120, 150),
 'economy': (810, 255),
 'duress': (867, 261),
 'scramble': (910, 240),
 'encircled': (961, 255),
 'outnumbered': (1013, 360),
 'gauntlet': (1075, 380)}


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
