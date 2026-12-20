"""Trusted adapter profile. Importable without simulator dependencies."""
from config_schema import validate_engine_versions


SCHEMA_VERSION = "1.0.0"
BENCHMARK = "towermind"
FIELDS = {"level_id", "engine_versions", "engine_archive_sha256"}
METRICS = {"native_return", "exam_score"}
LEVEL_SECONDS = {4: 3600, 5: 3600, 6: 2400, 7: 2400, 8: 2400}
SEEDS = (101, 203, 307, 409, 503)
INITIAL_HEALTH = 20
WAIT = "0 0 6"
COORDINATE = r"-?(?:[0-2](?:\.[0-9]{1,9})?|3(?:\.0{1,9})?)"
ACTION_PATTERN = rf"{COORDINATE} {COORDINATE} (?:[0-9]|1[01])"
ACTION_LENGTH = 28
PROFILES = {"player-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {
    "images": True, "action_mode": "text", "timing": "action-stepped", "native_truncation": True,
}
ARCHIVE_SHA256 = "153f363150f5e33f4827599498e2d7bda504045a4ae258e013bb504ea4273e19"
ENGINE_VERSIONS = {
    "mlagents-envs": "1.1.0",
    "gym": "0.26.2",
    "numpy": "1.23.5",
    "grpcio": "1.48.2",
    "protobuf": "3.20.3",
    "opencv-python-headless": "4.10.0.84",
}


def validate(value):
    validate_engine_versions(value["engine_versions"], ENGINE_VERSIONS)
    level = value["level_id"]
    if type(level) is not int or not 0 <= level <= 8 or value["env_id"] != f"TowerMind-Level-{level}":
        raise ValueError("unsupported native TowerMind level")
    if value["family"] == "development":
        # The level-zero fixture exercises native budget stops without exam settlement.
        if (level, value["seed"], value["metric_spec"]["primary"]) != (0, 42, "native_return"):
            raise ValueError("unexpected development fixture")
    elif (level not in LEVEL_SECONDS or value["family"] != f"level-{level}"
          or value["seed"] not in SEEDS or value["max_steps"] is not None
          or value["metric_spec"]["primary"] != "exam_score"
          or value["initial_state_sha256"] == "0" * 64):
        raise ValueError("unexpected TowerMind exam level, seed, budget or grading profile")
    if value["engine_archive_sha256"] != ARCHIVE_SHA256:
        raise ValueError("unsupported native TowerMind archive")
    if value["capabilities"] != CAPABILITIES:
        raise ValueError("TowerMind requires the RGB action-stepped profile")
    if value["metric_spec"]["success_label"] != "native_level_completed":
        raise ValueError("unsupported TowerMind success label")


def exam_points(health):
    """Only called for naturally terminated episodes."""
    if type(health) is not int or not 0 <= health <= INITIAL_HEALTH:
        raise ValueError("invalid terminal base health")
    return health * 5
