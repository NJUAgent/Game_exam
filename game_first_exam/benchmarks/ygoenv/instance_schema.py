"""Trusted YGOEnv configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'ygoenv'
FIELDS = {'native_env_id', 'deck1', 'deck2', 'opponent', 'opponent_checkpoint',
          'max_options', 'n_history_actions', 'play_mode', 'native_max_steps',
          'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'winner', 'final_reward', 'battle_len', 'native_done'}
PROFILES = {'state-json-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (native decision budget, frozen opponent policy)
TASKS = {
    'blue-eyes': (1000, 'random'),
    'mirror-match': (1000, 'rule'),
    'rl-challenge': (2000, 'pretrained'),
}
ENGINE_VERSIONS = {'gym': '0.26.2', 'gymnasium': '1.1.1', 'numpy': '1.26.4'}
ENGINE_COMMIT = 'dbf5142d49aab2e6beb4150788d4fffec39ae3e5'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported YGOEnv family')
    budget, opponent = TASKS[family]
    if value['native_max_steps'] != budget or value['opponent'] != opponent:
        raise ValueError('unsupported YGOEnv family/defaults')
    if value['native_env_id'] != 'YGOPro-v1':
        raise ValueError('unsupported YGOEnv native env id')
    for name in ('deck1', 'deck2'):
        deck = value[name]
        if not isinstance(deck, str) or not deck.startswith('/') or not deck.endswith('.ydk'):
            raise ValueError(f'YGOEnv requires an absolute {name} path (.ydk)')
    checkpoint = value['opponent_checkpoint']
    if opponent == 'pretrained':
        if not isinstance(checkpoint, str) or not checkpoint.startswith('/'):
            raise ValueError('the YGOEnv RL-challenge exam needs a frozen absolute opponent checkpoint path')
    elif checkpoint is not None:
        raise ValueError('a non-pretrained YGOEnv exam carries no opponent checkpoint')
    if value['max_options'] != 24 or value['n_history_actions'] != 32:
        raise ValueError('preserve the native YGOEnv decision/tensor settings')
    if value['play_mode'] != 'self':
        raise ValueError('YGOEnv exams run the native self-play (caller-driven) mode')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native YGOEnv decision budget without an extra cap')
    if value['capabilities']['action_mode'] != 'text' or value['capabilities']['images']:
        raise ValueError('YGOEnv uses a textual option index and state observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported YGOEnv source')
