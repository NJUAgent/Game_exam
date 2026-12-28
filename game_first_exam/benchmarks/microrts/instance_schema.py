"""Frozen MicroRTS map, native tick limit, and built-in opponents."""
SCHEMA_VERSION = "1.0.0"
BENCHMARK = "microrts"
FIELDS = {"engine_version", "native_max_steps", "opponent"}
METRICS = {"success", "outcome"}
PROFILES = {"native-grid-v1"}
REDUCERS = {("family_macro", "1.0.0")}
OPPONENTS = {"worker-rush": "workerRushAI", "light-rush": "lightRushAI"}


def validate(value):
    if (value["engine_version"] != "0.6.0" or value["opponent"] != OPPONENTS.get(value["family"])
            or value["env_id"] != "maps/16x16/basesWorkers16x16.xml"
            or type(value["native_max_steps"]) is not int or value["native_max_steps"] != 2000
            or value["max_steps"] is not None):
        raise ValueError("unknown frozen MicroRTS configuration")
