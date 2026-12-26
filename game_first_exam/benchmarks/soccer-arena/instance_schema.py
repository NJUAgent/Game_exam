import json

BENCHMARK = "soccer-arena"
SCHEMA_VERSION = "1.0.0"
PROGRAM = "soccer-arena-program/1.0"
FIELDS = {"development_s", "practice_seeds", "official_seeds", "official_repeats_per_side", "practice_opponent_sha256", "half_seconds"}
METRICS = {"xgd"}
REDUCERS = {("family_macro", "1.0.0")}
PROFILES = {"soccer-brain-kit-v1", "soccer-live-digest-v1"}


def validate(instance):
    live = instance["family"] == "vs-baseline"
    expected = {
        "schema_version": "game-instance/2.2",
        "adapter_version": "1.0.0",
        "benchmark": BENCHMARK,
        "protocol": "soccer-arena-live/1.0" if live else PROGRAM,
        "observation_profile": "soccer-live-digest-v1" if live else "soccer-brain-kit-v1",
        "capabilities": {"images": False, "action_mode": "javascript",
                         "timing": "realtime" if live else "sealed-submission", "native_truncation": False},
        "metric_spec": {"primary": "xgd", "reducer": "family_macro", "reducer_version": "1.0.0",
                        "success_label": "positive_xg_difference"},
        "env_id": "soccer-arena-" + ("vs-baseline" if live else "agent-duel") + "-v2",
        "family": "vs-baseline" if live else "agent-duel",
        "development_s": 900 if live else 1800,
        "practice_seeds": [] if live else [1, 2, 3],
        "official_seeds": list(range(7003, 7010)),
        "seed": 7003,
        "half_seconds": 300,
        "official_repeats_per_side": 2,
        "max_steps": None,
    }
    actual = {key: instance[key] for key in expected}
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("unsupported Soccer Arena rules")
