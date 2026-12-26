"""Trusted bindings for the LSY program submission protocol (stdlib only)."""

BENCHMARK = "lsy_drone_racing"
SCHEMA_VERSION = "1.0.0"
PROGRAM = "lsy-drone-racing-program/1.0"
FIELDS = {"program_protocol", "development_s", "practice_level", "official_level", "races", "native_max_steps"}
PROFILES = {"state-16-v1"}
METRICS = {"completion_rate"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(x):
    if (x["program_protocol"] != PROGRAM or x["family"] != "level2" or x["env_id"] != "DroneRacing-v0"
            or x["seed"] != 1337 or x["max_steps"] is not None
            or x["metric_spec"]["success_label"] != "qualified"
            or x["capabilities"] != dict(images=False, action_mode="text",
                                         timing="action-stepped", native_truncation=True)
            or x["initial_state_sha256"] != "852ba1c9518b58724fa2d57bec28f2d4ba6ba18120894bb5f696f05f7e044a5a"):
        raise ValueError("unrecognized LSY settings")
    for k, expected in dict(development_s=1800, races=20, native_max_steps=1500,
                            practice_level=0, official_level=2).items():
        if type(x[k]) is not int or x[k] != expected:
            raise ValueError("unexpected " + k)
