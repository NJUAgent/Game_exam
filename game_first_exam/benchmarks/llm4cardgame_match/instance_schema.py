"""Native multi-hand LLM4CardGame profiles; trusted-side private initialization."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'llm4cardgame_match'
FIELDS = {'engine_versions', 'engine_commit', 'controlled_role', 'opponent_seed', 'hands', 'seed_policy'}
PRIVATE_SEED_FIELDS = frozenset({'seed', 'opponent_seed'})
RECORD_PUBLIC_OBSERVATIONS = True
METRICS = {'native_score'}
PROFILES = {'seat-information-match-v1'}
REDUCERS = {('llm4cardgame_match', '1.0.0'), ('llm4cardgame_match', '1.1.0')}
COMMIT = '718a5c920bf3361e34178a38f3b80458e176b351'


def validate(value):
    validate_engine_versions(value['engine_versions'], {'rlcard': '1.2.0', 'numpy': '1.26.4'})
    if value['engine_commit'] != COMMIT:
        raise ValueError('unsupported DouZero source')
    profiles = {('doudizhu', 'landlord'): 'doudizhu-landlord',
                ('doudizhu', 'farmer'): 'doudizhu-farmer', ('uno', '0'): 'uno'}
    for name in ('leduc-holdem', 'limit-holdem', 'no-limit-holdem', 'gin-rummy'):
        profiles[(name, '0')] = name
    if profiles.get((value['env_id'], value['controlled_role'])) != value['family']:
        raise ValueError('unknown game/role profile')
    if value['seed_policy'] not in {'private-seed-v1', 'frozen-v1'}:
        raise ValueError('unknown seed policy')
    if type(value['opponent_seed']) is not int or not 0 <= value['opponent_seed'] < 2**31:
        raise ValueError('invalid public opponent-seed placeholder')
    if value['seed_policy'] == 'private-seed-v1' and (value['seed'] != 0 or value['opponent_seed'] != 0):
        raise ValueError('private profile must use non-secret zero placeholders')
    if type(value['hands']) is not int or not 1 <= value['hands'] <= 1000:
        raise ValueError('match must contain 1 to 1000 hands')
    if value['max_steps'] != 250000:
        raise ValueError('unsupported outer decision budget')
    if value['capabilities'] != {'images': False, 'action_mode': 'text',
                                 'timing': 'action-stepped', 'native_truncation': False}:
        raise ValueError('unsupported match capabilities')
    version = value['metric_spec'].get('reducer_version')
    if version not in ({'1.0.0', '1.1.0'} if value['env_id'] in {'doudizhu', 'uno'} else {'1.1.0'}):
        raise ValueError('unsupported native match reducer')
    if value['metric_spec'] != {'primary': 'native_score', 'reducer': 'llm4cardgame_match',
            'reducer_version': version, 'success_label': 'completed_required_hands'}:
        raise ValueError('unsupported match scoring')
