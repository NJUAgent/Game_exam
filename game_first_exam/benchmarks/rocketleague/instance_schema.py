SCHEMA_VERSION = "1.0.0"
BENCHMARK = "rocketleague"
FIELDS = {"engine_commit"}
METRICS = {"goal_share"}
PROFILES = {"native-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}


MATCH_STEPS = {"open": 192, "standard": 156, "limited-boost": 132, "sprint": 114}


def validate(value):
    if value["seed"] != 42 or value["engine_commit"] != "e5ddb16df85b91a1d17bb0577621cc7c5e65d738":
        raise ValueError("unknown GameWorld-Games version")
    budget = MATCH_STEPS.get(value["family"], 0)
    if value["env_id"] != "rocket-league-2d" or value["max_steps"] != budget:
        raise ValueError("Unexpected engine, family or action budget")
    if value["metric_spec"] != {"primary": "goal_share", "reducer": "family_macro",
                               "reducer_version": "1.0.0", "success_label": "match_won"}:
        raise ValueError("Unexpected goal-share metric")
