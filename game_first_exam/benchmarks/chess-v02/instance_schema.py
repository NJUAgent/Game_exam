"""Public candidate fixture identities. New official holdout positions stay private."""

from config_schema import validate_engine_versions

BENCHMARK = "chess-v02"
SCHEMA_VERSION = "1.0.0"
PROFILES = {"chess-public-board-native-v1"}
METRICS = {"match_points"}
REDUCERS = {("family_macro", "1.0.0")}
FIELDS = {"engine_versions", "engine_commit", "engine_wheel_sha256", "controlled_agent",
          "initialization_policy", "opponent_policy", "opponent_seed", "tool_policy", "opening_id", "opening_uci"}
VERSIONS = {"pettingzoo": "1.27.0", "chess": "1.11.2", "gymnasium": "1.0.0",
            "numpy": "1.26.4", "pygame-ce": "2.5.6"}
OPENINGS = {
    "italian": (["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5", "c2c3", "g8f6"], 88134005),
    "french": (["e2e4", "e7e6", "d2d4", "d7d5", "b1c3", "g8f6", "f1d3", "f8e7"], 2536810676),
}
POLICIES = {"research-h": "hash-legal-v1", "research-s": "negamax-ab-2000-v1",
            "research-s2-512": "stockfish-17.1-avx2-n512"}


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    expected = {
        "env_id": "classic/chess-v6", "controlled_agent": "player_0", "max_steps": 128,
        "tool_policy": "self-authored-stdlib-offline-v1",
        "engine_commit": "7221e4b15873a8b16555fda038a77a6ae595e88d",
        "engine_wheel_sha256": "075a6ab7c32d32d9a674f1af395010198bf09c172341aa38fa5415461601ac61",
        "capabilities": {"images": False, "action_mode": "enum", "timing": "action-stepped",
                         "native_truncation": True},
        "metric_spec": {"primary": "match_points", "reducer": "family_macro", "reducer_version": "1.0.0",
                        "success_label": "native_white_win"},
    }
    if value["family"] == "standard-start":
        expected.update(initialization_policy="native-start-v1", opening_id="start", opening_uci=[],
                        opponent_policy="hash-legal-v1",
                        seed=2117382936, opponent_seed=2117382936)
    else:
        if value.get("opening_id") not in OPENINGS or value["family"] not in POLICIES:
            raise ValueError("unknown v0.2 Chess fixture")
        moves, seed = OPENINGS[value["opening_id"]]
        expected.update(initialization_policy="native-eight-ply-v1", opening_uci=moves,
                        opponent_policy=POLICIES[value["family"]], seed=seed % (2**31), opponent_seed=seed)
    for field, frozen in expected.items():
        actual = value.get(field)
        if type(actual) is not type(frozen) or actual != frozen:
            raise ValueError(f"unsupported v0.2 Chess {field}")
