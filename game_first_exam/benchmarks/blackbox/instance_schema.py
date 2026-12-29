from config_schema import HASH, validate_engine_versions

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "blackbox"
FIELDS = {"engine_commit", "engine_versions", "params", "interaction", "controller_sha256"}
METRICS = {"normalized_score"}
PROFILES = {"native-board-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}
PRESETS = {
    "compact": ("w5h5m3M3", 92381604, 64, "97b5ceaf95d2c44aaaa9ca1541885cf7a5c82c880bb0ef2fee788cc3a48af3a6"),
    "classic": ("w16h16m10M16", 34208917, 320, "c0c5e26eb9de1cee084b664f5a9e0939067f3658a199da0a2881904ef0157049"),
    "variable": ("w20h20m13M22", 79655381, 420, "ad3be5df209fc604c6ab531dfe448672f776064d96dbc91b4c9a7a644d3a8959"),
}


def validate(value):
    validate_engine_versions(value["engine_versions"], {"gymnasium": "1.1.1", "numpy": "2.2.6", "pygame": "2.6.1"})
    if (value["engine_commit"] != "9116c7b19b492993449e0c55b579c71e0c818d23"
            or value["env_id"] != "rlp/BlackBox-v0" or value["family"] not in PRESETS
            or (value["params"], value["seed"], value["max_steps"], value["initial_state_sha256"]) != PRESETS[value["family"]]
            or value["capabilities"] != dict(images=True, action_mode="text", timing="action-stepped", native_truncation=False)
            or value["metric_spec"]["success_label"] != "native_solved"):
        raise ValueError("invalid frozen Black Box profile")
    digest = value["controller_sha256"]
    if not ((value["interaction"] == "interactive" and digest is None)
            or (value["interaction"] == "frozen" and isinstance(digest, str) and HASH.fullmatch(digest))):
        raise ValueError("invalid Black Box controller binding")
