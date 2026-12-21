"""Trusted profiles for the Science Birds Novelty game-playing interface."""

BENCHMARK = "science_birds_novelty"
SCHEMA_VERSION = "1.0.0"
PROBE_PROTOCOL = "science-birds-novelty/gpi"
SOURCE_COMMIT = "1bc38e50bdcfd2eef4b3ecbd5ef693995486c075"
LINUX_ASSET_SHA256 = "758043c6bba25dce842048cf2c5e426a611b828b4ad917718bb4e9cb65ae4b0d"
CLIENT_SHA256 = "f6e99601bfec34400454490437596f7e838363471f437bcaf5eebfba5dd23503"
FIELDS = {"native"}
METRICS = {"native_level_score", "native_state"}
PROFILES = {"native-gpi-training", "native-gpi-competition"}
REDUCERS = {("family_macro", "1.0.0")}


CAPABILITIES = {"images": True, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
LEVELS = {
    "type30": "./Levels/novelty_level_36/type30/Levels/00153_1_0_3_36.xml",
    "easy": "./Levels/novelty_level_37/type70/Levels/00318_1_0_7_37.xml",
    "medium": "./Levels/novelty_level_36/type30/Levels/00153_1_0_3_36.xml",
    "hard": "./Levels/novelty_level_38/type80/Levels/00101_0_0_8_38.xml",
}


def validate(value):
    if not isinstance(value, dict) or value.get("protocol") != "game-standard/2.2":
        return validate_native(value)
    native = value["native"]
    validate_native(native)
    if (value["family"] != "novelty" or value["capabilities"] != CAPABILITIES
            or value["observation_profile"] != "native-gpi-competition" or value["max_steps"] != 8
            or value["metric_spec"]["primary"] != "native_level_score"
            or value["metric_spec"]["success_label"] != "level_won"
            or value["seed"] != native.get("seed", 0)):
        raise ValueError("inconsistent science_birds_novelty exam configuration")
    if value["env_id"] not in LEVELS or native["mode"] != "competition" or value["seed"] != 0:
        raise ValueError("unknown GPI level")


def validate_native(value):
    if not isinstance(value, dict) or set(value) != {
        "benchmark", "protocol", "source_commit", "linux_asset_sha256", "mode",
    }:
        raise ValueError("unexpected Science Birds Novelty environment fields")
    if (value["benchmark"], value["protocol"], value["source_commit"], value["linux_asset_sha256"]) != (
        BENCHMARK, PROBE_PROTOCOL, SOURCE_COMMIT, LINUX_ASSET_SHA256,
    ):
        raise ValueError("expected the pinned Science Birds Novelty client and Linux asset")
    if value["mode"] not in ("training", "competition"):
        raise ValueError("unknown native GPI mode")
