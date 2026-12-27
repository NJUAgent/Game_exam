"""One frozen 12-match series, with a pre-calibrated target bank per map."""
BENCHMARK = "halite"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-league-v3"}
PRIMARY = "league_score"
METRICS = {PRIMARY}
REDUCERS = {("family_macro", "1.0.0")}
SEED = 101
TURNS = 120
OPENING = 5000
TIERS = (3, 4, 5)
MAPS = ((101, 2), (111, 4), (103, 2), (113, 4))
# Cycle all tiers on each board before changing the opening.
SCHEDULE = tuple((seed, players, tier, 18000 if players == 2 else 11000)
                 for seed, players in MAPS for tier in TIERS)
TARGETS = tuple(row[3] for row in SCHEDULE)


def validate(value):
    if (value["family"], value["env_id"]) != ("league", "halite-league"):
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != (SEED, TURNS * len(TARGETS)):
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": PRIMARY, "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
