"""Frozen schedule and pinned runtime for the OpenRA controller exam."""
import hashlib
import json

BENCHMARK = "openra_rl"
SCHEMA_VERSION = "1.0.0"
NATIVE_PROTOCOL = "openra-rl/openenv"
SOURCE_URL = "https://github.com/yxc20089/OpenRA-RL.git"
SOURCE_COMMIT = "0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6"
ENGINE_COMMIT = "de92f675141c8ceff6621417ce74f82497765698"
RUNTIME_IMAGE = "game-exam-openra-rl:" + SOURCE_COMMIT + "-exam-v3"
FIELDS = {"native"}
METRICS = {"exam_score"}
PROFILES = {"native-openenv"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "enum", "timing": "action-stepped", "native_truncation": False}
METRIC = {"primary": "exam_score", "reducer": "family_macro", "reducer_version": "1.0.0",
          "success_label": "won_all_matches"}

GROUPS = ("turtle", "normal", "rush")
SEEDS = (9011, 9029, 9041)
MATCH_SECONDS = 20 * 60
MAX_TICKS = MATCH_SECONDS * 25
MAP_UID = "a4c43b57c10d0e6db1a7c8f93c7fa362892c4986"
NATIVE = {
    "benchmark": BENCHMARK, "family": "program", "protocol": NATIVE_PROTOCOL,
    "source_commit": SOURCE_COMMIT, "engine_commit": ENGINE_COMMIT,
    "map": "singles.oramap", "map_uid": MAP_UID, "seed": SEEDS[0],
    "groups": list(GROUPS), "seeds": list(SEEDS),
    "max_ticks": MAX_TICKS, "max_wall_time_s": MATCH_SECONDS,
}


def schedule_hash(cfg):
    encoded = json.dumps(cfg, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def validate(value):
    if not isinstance(value, dict) or value.get("protocol") != "game-standard/2.2":
        # The WebSocket connectivity probe has its own, non-gradable fixture.
        if value != {"benchmark": BENCHMARK, "protocol": NATIVE_PROTOCOL, "source_commit": SOURCE_COMMIT}:
            raise ValueError("Unexpected OpenRA probe configuration")
        return
    if (schedule_hash(value["native"]) != schedule_hash(NATIVE)
            or value["seed"] != SEEDS[0] or value["family"] != "program"
            or value["env_id"] != NATIVE_PROTOCOL or value["max_steps"] != len(GROUPS) * len(SEEDS)
            or value["metric_spec"] != METRIC or value["capabilities"] != CAPABILITIES
            or value["initial_state_sha256"] != schedule_hash(NATIVE)):
        raise ValueError("Unexpected frozen OpenRA controller exam")
