"""Trusted Procgen instance registry."""
from config_schema import validate_engine_versions

GOALS = {
    "bigfish": "Eat smaller fish and avoid larger fish until you grow enough to win.",
    "bossfight": "Dodge incoming projectiles and damage the boss when its shield drops.",
    "caveflyer": "Pilot the ship through the cave to the exit.",
    "chaser": "Collect the green orbs and avoid enemies while they are dangerous.",
    "climber": "Climb the platforms and collect all the stars.",
    "coinrun": "Collect the coin at the end of the level.",
    "dodgeball": "Hit the enemies with dodgeballs and reach the unlocked exit.",
    "fruitbot": "Collect fruit, avoid other objects, and reach the end of the level.",
    "heist": "Use keys to open doors of the same color and collect the gem.",
    "jumper": "Find the carrot and avoid the spikes.",
    "leaper": "Cross the road and river to reach the finish.",
    "maze": "Navigate the maze to reach the cheese.",
    "miner": "Collect all the diamonds and reach the exit while avoiding falling objects.",
    "ninja": "Jump across the platforms and collect the mushroom.",
    "plunder": "Hit enemy ships matching the target indicator and avoid friendly ships.",
    "starpilot": "Pilot your ship through the scrolling level, dodging obstacles and enemy fire.",
}
BENCHMARK = "procgen"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"game", "distribution_mode", "engine_versions"}
METRICS = {"native_return", "level_complete", "native_episode_ended"}
PROFILES = {"native-rgb-64-v1"}
REDUCERS = {("family_macro", "1.0.0")}
ENGINE_VERSIONS = {"procgen": "0.10.7", "gym3": "0.3.3", "numpy": "1.26.4"}
CAPABILITIES = {"images": True, "action_mode": "enum", "timing": "action-stepped", "native_truncation": False}
METRIC_SPEC = {"primary": "native_return", "reducer": "family_macro",
               "reducer_version": "1.0.0", "success_label": "native_level_complete"}


def validate(instance):
    validate_engine_versions(instance["engine_versions"], ENGINE_VERSIONS)
    game, mode = instance["game"], instance["distribution_mode"]
    if type(game) is not str or game not in GOALS or mode not in ("easy", "hard"):
        raise ValueError("Unsupported Procgen game or distribution")
    if instance["env_id"] != f"procgen-{game}-v0" or instance["family"] != f"procgen-{game}":
        raise ValueError("Procgen game does not match identity fields")
    if instance["capabilities"] != CAPABILITIES or instance["metric_spec"] != METRIC_SPEC:
        raise ValueError("Unsupported Procgen capabilities or metric")
    if type(instance["max_steps"]) is not int or not 1 <= instance["max_steps"] <= 1000:
        raise ValueError("Procgen requires a public cap of up to 1000 actions")
