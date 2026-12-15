"""Frozen Connect Four settings shared by the host and isolated verifier."""

BENCHMARK = "connectfour"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_version", "opponent_policy", "opponent_seed", "controlled_agent"}
PROFILES = {"native-rgb-board-v1"}
METRICS = {"win_rate"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(value):
    policies = {"fixed-opponent": "block-win-hash-v1", "search-four": "search-four", "search-seven": "search-seven",
                "search-nine": "search-nine", "search-ten": "search-ten"}
    if value["family"] not in policies:
        raise ValueError("Unknown opponent")
    policy = policies[value["family"]]
    expected = {
        "seed": 42, "env_id": "connect_four_v3",
        "engine_version": "1.26.1", "controlled_agent": "player_0",
        "opponent_policy": policy, "opponent_seed": 2117382936,
        "capabilities": {"images": True, "action_mode": "enum", "timing": "action-stepped",
                         "native_truncation": True},
        "metric_spec": {"primary": "win_rate", "reducer": "family_macro",
                        "reducer_version": "1.0.0", "success_label": "three_red_wins"},
    }
    for key, frozen in expected.items():
        if value[key] != frozen:
            raise ValueError(f"Unsupported Connect Four {key}")
    if value["max_steps"] != 63:
        raise ValueError("Connect Four has at most 21 Red turns per game")
