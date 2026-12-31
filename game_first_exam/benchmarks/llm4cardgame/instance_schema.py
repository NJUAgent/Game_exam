"""Frozen public RLCard subset of LLM4CardGame; no engine imports in preflight."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'llm4cardgame'
FIELDS = {'engine_versions', 'upstream_commit', 'controlled_player', 'opponent', 'opponent_seed'}
METRICS = {'win_score'}
PROFILES = {'player-information-v1'}
REDUCERS = {('family_macro', '1.0.0')}
GAMES = {'leduc-holdem', 'limit-holdem', 'no-limit-holdem', 'uno', 'gin-rummy'}
COMMIT = '34c278506b857466291bbd5bb31ca12e8cffd16d'


def validate(value):
    validate_engine_versions(value['engine_versions'], {'rlcard': '1.2.0', 'numpy': '1.26.4'})
    if value['env_id'] not in GAMES or value['family'] != value['env_id']:
        raise ValueError('unsupported card game/family')
    if value['upstream_commit'] != COMMIT:
        raise ValueError('unsupported LLM4CardGame reference')
    if type(value['controlled_player']) is not int or value['controlled_player'] not in (0, 1):
        raise ValueError('controlled_player must be seat 0 or 1')
    if value['opponent'] != 'uniform-legal-v1':
        raise ValueError('unsupported opponent')
    if type(value['opponent_seed']) is not int or not 0 <= value['opponent_seed'] < 2**31:
        raise ValueError('invalid opponent seed')
    expected = {'images': False, 'action_mode': 'enum', 'timing': 'action-stepped', 'native_truncation': False}
    if value['capabilities'] != expected or value['max_steps'] != 512:
        raise ValueError('unsupported capabilities or decision budget')
    if value['metric_spec'] != {'primary': 'win_score', 'reducer': 'family_macro',
                                'reducer_version': '1.0.0', 'success_label': 'positive_native_payoff'}:
        raise ValueError('unsupported card metric profile')
