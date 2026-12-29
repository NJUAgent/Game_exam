from config_schema import HASH, mapping, validate_engine_versions

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "lix"
FIELDS = {"engine_versions", "initial", "required", "asset_sha256"}
METRICS = {"rescue_score"}
PROFILES = {"native-map-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}
FAMILIES = {"gap-crossing": (8, 7), "switchback": (10, 10), "split-rescue": (12, 12)}


def validate(value):
    validate_engine_versions(value["engine_versions"], {"lix": "0.10.36"})
    assets = value["asset_sha256"]
    mapping(assets, {"level.txt"}, label="Lix assets")
    if not isinstance(assets["level.txt"], str) or not HASH.fullmatch(assets["level.txt"]):
        raise ValueError("invalid Lix level hash")
    counts = FAMILIES.get(value["family"])
    if (value["env_id"] != "Lix/Singleplayer-v0" or value["seed"] != 0
            or value["max_steps"] != 1200 or value["family"] not in FAMILIES
            or any(type(value[key]) is not int for key in ("initial", "required"))
            or (value["initial"], value["required"]) != counts
            or value["capabilities"] != {"images": True, "action_mode": "text",
                                         "timing": "action-stepped", "native_truncation": False}
            or value["metric_spec"]["success_label"] != "native_solved"):
        raise ValueError("invalid frozen Lix profile")
