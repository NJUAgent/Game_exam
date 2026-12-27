SCHEMA_VERSION = "1.0.0"
BENCHMARK = "pacman"
FIELDS = {"engine_commit", "early_stop_policy"}
METRICS = {"score_fraction"}
PROFILES = {"native-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(value):
    if value["early_stop_policy"] != "score-at-least-2000":
        raise ValueError("Unexpected score cap")
    if value["engine_commit"] != "e5ddb16df85b91a1d17bb0577621cc7c5e65d738":
        raise ValueError("unknown GameWorld-Games version")
    if (value["env_id"], value["max_steps"]) != ('pacman', 240):
        raise ValueError("Unexpected engine or action budget")
    if value["seed"] not in (42, 43, 44) or value["family"] != f'seed-{value["seed"]}':
        raise ValueError("Unexpected Pac-Man seed")
    if value["metric_spec"] != {"primary": "score_fraction", "reducer": "family_macro",
                               "reducer_version": "1.0.0", "success_label": "native_2000_points"}:
        raise ValueError("unknown Pac-Man task configuration")
