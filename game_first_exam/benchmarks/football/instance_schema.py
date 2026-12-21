"""Canonical Football Academy scenarios and native scoring."""
SCHEMA_VERSION = "1.0.0"
BENCHMARK = "football"
FIELDS = {"engine_version"}
METRICS = {"success", "native_return", "home_goals"}
PROFILES = {"football-tracking-v1"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {"run-and-finish": "academy_run_to_score_with_keeper",
             "pass-and-finish": "academy_pass_and_shoot_with_keeper",
             "three-on-one": "academy_3_vs_1_with_keeper"}


def validate(value):
    if (value["engine_version"] != "2.10.3" or value["env_id"] != SCENARIOS.get(value["family"])
            or value["max_steps"] is not None):
        raise ValueError("unknown frozen Football Academy configuration")
