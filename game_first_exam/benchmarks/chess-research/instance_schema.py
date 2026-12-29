"""Trusted Chess configuration, usable without native dependencies."""
from config_schema import validate_engine_versions

BENCHMARK = 'chess-research'
SCHEMA_VERSION = '1.0.0'
ENV_ID = 'classic/chess-v6'
PROFILE = 'chess-public-board-native-v1'
PROFILES = {PROFILE}
METRICS = {'match_points'}
REDUCERS = {('family_macro', '1.0.0')}
FIELDS = {'engine_versions', 'engine_commit', 'engine_wheel_sha256', 'controlled_agent',
          'initialization_policy', 'opponent_policy', 'opponent_seed', 'tool_policy', 'opening_id', 'opening_uci'}
VERSIONS = {'pettingzoo': '1.27.0', 'chess': '1.11.2', 'gymnasium': '1.0.0',
            'numpy': '1.26.4', 'pygame-ce': '2.5.6'}
COMMIT = '7221e4b15873a8b16555fda038a77a6ae595e88d'
WHEEL = '075a6ab7c32d32d9a674f1af395010198bf09c172341aa38fa5415461601ac61'


FROZEN_OPENINGS = {
    'italian': (['e2e4', 'e7e5', 'g1f3', 'b8c6', 'f1c4', 'f8c5', 'c2c3', 'g8f6'], 88134005), 'french': (['e2e4', 'e7e6', 'd2d4', 'd7d5', 'b1c3', 'g8f6', 'f1d3', 'f8e7'], 2536810676)
}
FAMILIES = {'research-h': 'hash-legal-v1', 'research-m': 'material-v1', 'research-s': 'negamax-ab-2000-v1'}



def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    opening = FROZEN_OPENINGS.get(value["opening_id"])
    policy = FAMILIES.get(value["family"])
    if opening is None or policy is None:
        raise ValueError("unknown frozen research Chess opening or family")
    moves, seed = opening
    expected = {
        "env_id": ENV_ID, "controlled_agent": "player_0", "initialization_policy": "native-eight-ply-v1",
        "engine_commit": COMMIT, "engine_wheel_sha256": WHEEL,
        "opponent_policy": policy, "opening_uci": moves,
        "tool_policy": "self-authored-stdlib-offline-v1", "max_steps": 128,
        "capabilities": {"images": False, "action_mode": "enum", "timing": "action-stepped",
                         "native_truncation": True},
        "metric_spec": {"primary": "match_points", "reducer": "family_macro",
                        "reducer_version": "1.0.0", "success_label": "native_white_win"},
    }
    for field, frozen in expected.items():
        if value[field] != frozen:
            raise ValueError(f"unsupported research Chess {field}")
    if type(value["opponent_seed"]) is not int or value["opponent_seed"] != seed or value["seed"] != seed % (2**31):
        raise ValueError("unsupported research Chess seeds")
