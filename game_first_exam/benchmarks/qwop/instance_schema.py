"""Frozen native QWOP Gym profiles for the standard exam."""
from typing import NamedTuple

BENCHMARK = "qwop"
SCHEMA_VERSION = "1.0.0"
GYM_VERSION = "1.0.1"
GAME_SHA256 = "da9b65116d3a2ce36e8a6617ae2c9d16da8519b9ed38ae3d4ff31d7cef5b1e21"
FIELDS = {"gym_version", "game_sha256"}
METRICS = {"exam_score"}
PROFILES = {"native-gym-60-float"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "enum", "timing": "action-stepped", "native_truncation": False}


class Event(NamedTuple):
    difficulty: str
    seed: int
    steps: int
    weight: int


EVENTS = {
    "start": Event("easy", 1, 300, 20),
    "precision-stop": Event("medium", 2, 1200, 40),
    "stop-and-go": Event("hard", 3, 3600, 40),
}


def validate(value):
    event = EVENTS.get(value["family"])
    if (event is None or value["env_id"] != "QWOP-v1" or value["gym_version"] != GYM_VERSION
            or value["game_sha256"] != GAME_SHA256 or value["capabilities"] != CAPABILITIES
            or value["seed"] != event.seed or value["max_steps"] != event.steps
            or value["metric_spec"]["success_label"] != "finish_line"):
        raise ValueError("inconsistent QWOP exam configuration")
