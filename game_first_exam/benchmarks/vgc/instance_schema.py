"""Trusted VGC configuration; no native engine imports.

The frozen instance pins one regulation, both teams, the fixed opponent policy and
the engine versions. Unknown fields, profiles, opponents or reducers are rejected
before any engine is constructed.
"""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'vgc'

# Game-specific instance fields beyond the common set (config_schema.COMMON).
FIELDS = {
    'reg',
    'team1',
    'team2',
    'opponent_policy',
    'engine_versions',
    'engine_commit',
    'battle_format',
    'team_source',
    'team_pool_sha256',
    'heldout_reg',
    'num_heldout_teams',
    'games_per_episode',
}

TEAM_SOURCES = {'fixed', 'heldout'}

METRICS = {'win', 'completion_score', 'native_return', 'native_steps', 'wins', 'games_played', 'battle_results'}

# One observation profile for now: player-visible battle fields and compatible action indices.
PROFILES = {'state-json-v2'}

REDUCERS = {('family_macro', '1.0.0')}

REGS = {'ma'}
OPPONENTS = {'random', 'max_base_power', 'simple_heuristics', 'bc', 'llm', 'sp', 'bcsp', 'sp16', 'bcsp16'}
FORMATS = {
    'ma': 'gen9championsvgc2026regma',
}

# Pin the poke-env fork and engine. Fill after a clean install (pip freeze / importlib.metadata).
# Expected values are exact strings; see SOURCE.json for the upstream commit.
ENGINE_VERSIONS = {
    'poke-env': '0.15.0',
}
ENGINE_COMMIT = '379a04628e42b2a2c94790c0788204b652f7ae1b'


HELDOUT_POOL = '08493d0de115d9747be1d2da411712d90e58975ea2221d26d5feb038550a9167'


def validate(value):
    if value['reg'] not in REGS:
        raise ValueError('unsupported VGC regulation')
    if value['battle_format'] != FORMATS[value['reg']]:
        raise ValueError('battle_format disagrees with regulation')
    if value['opponent_policy'] not in OPPONENTS:
        raise ValueError('unsupported opponent policy')
    if value['team_source'] not in TEAM_SOURCES:
        raise ValueError('unsupported team source')
    heldout = value['team_source'] == 'heldout'
    opponent = value['opponent_policy'].replace('_', '' if heldout else '-')
    if value['family'] != 'vs-' + opponent + ('-heldout' if heldout else ''):
        raise ValueError('VGC family disagrees with opponent or team source')
    if value['metric_spec']['primary'] != 'win':
        raise ValueError('VGC uses the scheduled win fraction')
    pool = (value['team_pool_sha256'], value['heldout_reg'], value['num_heldout_teams'])
    if heldout:
        if (pool != (HELDOUT_POOL, 'ma', 72) or value['team1'] is not None
                or value['team2'] is not None):
            raise ValueError('expected the frozen held-out pool')
    else:
        if any(field is not None for field in pool):
            raise ValueError('fixed VGC teams cannot specify a held-out pool')
        for key in ('team1', 'team2'):
            if not isinstance(value[key], str) or not value[key].strip():
                raise ValueError(f'{key} must be a nonempty Showdown team string')
        if value['team1'].strip() == value['team2'].strip():
            raise ValueError('mirror matchup is not a distinct frozen instance')
    expected = 5 if value['opponent_policy'] in {'sp', 'bcsp', 'sp16', 'bcsp16'} else 1
    if type(value['games_per_episode']) is not int or value['games_per_episode'] != expected:
        raise ValueError('games_per_episode disagrees with opponent policy')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported poke-env fork commit')
    # standard mode has no public action cap beyond the native battle turn limit.
    if value['max_steps'] is not None:
        raise ValueError('preserve the native battle limit without an extra action cap')
    if value['capabilities']['action_mode'] != 'text' or value['capabilities']['images']:
        raise ValueError('VGC joint actions use the text action grammar')
