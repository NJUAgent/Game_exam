"""Frozen researcher release of the Little Alchemy 2 experiment."""
from config_schema import validate_engine_versions

BENCHMARK = "little_alchemy2"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"source_commit", "release", "engine_versions", "challenge", "targets"}
METRICS = {"points"}
PROFILES = {"experiment-inventory-v1"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
SOURCE_COMMIT = "d6a685c8219ef5cbe01fe83939fcfba05f064397"
ENGINE_VERSIONS = {"experiment-adapter": "2.0.0"}
ASSET_SHA256 = {
    "gpt_gameprocess.py": "4b7abc2977e39e0ec454bea2dead248377d5981cd448629e312381f9d6c77f0c",
    "alchemy2Gametree.json": "897e36c0354a1ddad607bcb556da9fd5f3bb6464ae395642281471a74366a16a",
    "alchemy2CombinationTable.csv": "392f4668c2859361d7a6311414fe36ebb8cfc5c7128b679e390370143ed3ff25",
}
SUCCESS_LABEL = "full_credit"
INITIAL_STATE = "0bdfcbf1ff4e9060ab67cbadf20cc35428439e0572d10d9e873d06b76741d3e1"

# Each entry freezes its scoring family, action budget and public target values.
CHALLENGES = {
    "exploration": ("exploration", 100, {}),
    "glass-workshop": ("targeted", 60, {"glass": 10, "hourglass": 20, "mirror": 30, "telescope": 40}),
    "town-development": ("targeted", 60, {"house": 10, "city": 20, "factory": 30, "skyscraper": 40}),
    "farm-to-table": ("planning", 100, {"field": 10, "wheat": 15, "bread": 20, "cheese": 20, "sandwich": 35}),
    "moon-mission": ("planning", 100, {"moon": 10, "rocket": 15, "space station": 20, "astronaut": 20, "moon rover": 35}),
}


def points(discoveries, achieved, targets):
    if targets:
        return sum(targets[name] for name in achieved)
    return min(100, 1.25 * discoveries)


def validate(value):
    if value["env_id"] != "LLMs-Exploration-base" or value["seed"] != 0 or value["initial_state_sha256"] != INITIAL_STATE:
        raise ValueError("expected the deterministic Little Alchemy 2 base experiment")
    family, steps, targets = CHALLENGES.get(value["challenge"], (None, None, None))
    if (value["family"] != family or value["max_steps"] != steps or value["targets"] != targets
            or any(type(x) is not int for x in value["targets"].values())):
        raise ValueError("challenge, budget or target weights differ from the frozen exam")
    if value["source_commit"] != SOURCE_COMMIT or value["release"] != {"asset_sha256": ASSET_SHA256}:
        raise ValueError("unexpected experiment source or tables")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != SUCCESS_LABEL:
        raise ValueError("unsupported Little Alchemy 2 profile")
    validate_engine_versions(value["engine_versions"], ENGINE_VERSIONS)
