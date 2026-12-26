"""Host and independent verifier agree on the development task, never on private matches."""
import json
from pathlib import Path

BENCHMARK = "codingame"
SCHEMA_VERSION = "1.0.0"
PROTOCOL = "game-submission/1.0"
FIELDS = {"track"}
METRICS = {"submission_ready"}
PROFILES = {"native-stdin"}
REDUCERS = {("family_macro", "1.0.0")}
GAME = Path(__file__).parent


def instance(track, exam):
    catalog = json.loads((GAME / "catalog.json").read_text())
    if exam not in catalog or track not in catalog[exam]["tracks"]:
        raise ValueError("Unknown CodinGame task")
    config = catalog[exam]
    return dict(schema_version="game-submission-instance/1.0", protocol=PROTOCOL,
                benchmark=BENCHMARK, env_id=f"codingame-{track}-{exam}-standard",
                family=exam, seed=config["seed"], track=track,
                engine_commit=config["revision"], submission_files=["bot.py"],
                observation_profile="native-stdin",
                metric_spec=dict(primary="submission_ready", reducer="family_macro",
                                 reducer_version="1.0.0", success_label="practiced and frozen"))


def validate(value):
    if value != instance(value["track"], value["family"]):
        raise ValueError("Unexpected CodinGame task, engine or metric")
