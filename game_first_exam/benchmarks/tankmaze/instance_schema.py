BENCHMARK = "tankmaze"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"score_share"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = dict.fromkeys((
    "debut", "circuit", "corners", "gates", "sprint", "escort",
    "patrol", "rally", "chase", "series", "streak", "champion",
), (42, 155))

# The expansion records the gameplay seed directly.
for mode, tier in enumerate(("rookie", "regular", "veteran")):
    for index, name in enumerate(("slalom", "viaduct", "citadel", "fork")):
        SCENARIOS[f"{name}-{tier}"] = (101 + 10 * mode + index, 155)


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "score_share", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
