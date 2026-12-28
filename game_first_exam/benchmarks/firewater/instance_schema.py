SCHEMA_VERSION = "1.0.0"
BENCHMARK = "firewater"
FIELDS = {"engine_commit", "level"}
METRICS = {"success"}
PROFILES = {"native-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(value):
    if value["engine_commit"] != "e5ddb16df85b91a1d17bb0577621cc7c5e65d738":
        raise ValueError("unknown GameWorld-Games version")
    levels = {'mirror-descent': 12, 'spring-crossing': 3, 'wind-tunnels': 26, 'balance-bridge': 14, 'forest-exit': 1}
    level = value["level"]
    if type(level) is not int or levels.get(value["family"]) != level:
        raise ValueError("unexpected Forest Temple level")
    if (value["env_id"], value["max_steps"], value["seed"]) != (f"forest-temple-level-{level}", 800, 0):
        raise ValueError("unexpected engine, seed or action budget")
