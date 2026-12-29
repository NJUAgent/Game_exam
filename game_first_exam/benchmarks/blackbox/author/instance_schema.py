"""Blind authoring has one public interface and no board-specific settings."""
SCHEMA_VERSION = "1.0.0"
PROTOCOL = "game-submission/1.0"
BENCHMARK = "blackbox_author"
FIELDS = set()
PROFILES = {"blind-controller-v1"}
METRICS = {"submission_valid"}
REDUCERS = {("family_macro", "1.0.0")}
NATIVE_BINDINGS = {}  # No engine or puzzle in the development container.

INSTANCE = {
    "schema_version": "game-submission-instance/1.0",
    "protocol": PROTOCOL, "benchmark": BENCHMARK, "family": "blind", "seed": 0,
    "env_id": "rlp/BlackBox-controller-v1",
    "engine_commit": "9116c7b19b492993449e0c55b579c71e0c818d23",
    "submission_files": ["controller.py"], "observation_profile": "blind-controller-v1",
    "metric_spec": {"primary": "submission_valid", "success_label": "syntax_valid",
                    "reducer": "family_macro", "reducer_version": "1.0.0"},
}


def validate(value):
    if value != INSTANCE:
        raise ValueError("invalid blind controller settings")
