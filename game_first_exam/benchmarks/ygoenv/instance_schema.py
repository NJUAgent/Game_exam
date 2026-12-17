"""Trusted YGOEnv configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'ygoenv'
FIELDS = {'native_env_id', 'deck1', 'deck2', 'opponent', 'opponent_checkpoint',
          'max_options', 'n_history_actions', 'play_mode', 'native_max_steps',
          'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'final_reward', 'winner', 'win_reason', 'native_done'}
PROFILES = {'state-json-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (agent decision budget, frozen native play_mode, frozen opponent name)
# play_mode freezes the opponent seat inside the native engine: random = RandomAI,
# bot = GreedyAI; self = the RL-challenge exam where the adapter drives seat 1 with the
# upstream pretrained ygoai agent (release v0.1 0546_22750M.flax_model).
TASKS = {
    'blue-eyes': (1000, 'random', 'random'),
    'mirror-match': (1000, 'bot', 'rule'),
    'rl-challenge': (2000, 'self', 'pretrained'),
}
ENGINE_VERSIONS = {'gym': '0.26.2', 'gymnasium': '1.1.1', 'numpy': '1.26.4', 'jax': '0.4.28', 'flax': '0.8.4'}
ENGINE_COMMIT = 'dbf5142d49aab2e6beb4150788d4fffec39ae3e5'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported YGOEnv family')
    budget, play_mode, opponent = TASKS[family]
    if (value['native_max_steps'], value['play_mode'], value['opponent']) != (budget, play_mode, opponent):
        raise ValueError('unsupported YGOEnv family/defaults')
    if value['native_env_id'] != 'YGOPro-v1':
        raise ValueError('unsupported YGOEnv native env id')
    for name in ('deck1', 'deck2'):
        deck = value[name]
        if not isinstance(deck, str) or not deck or not all(c.isascii() and (c.isalnum() or c in '_-') for c in deck):
            raise ValueError(f'YGOEnv requires a frozen native deck name for {name}')
    checkpoint = value['opponent_checkpoint']
    if opponent == 'pretrained':
        if not isinstance(checkpoint, str) or not checkpoint.startswith('/') or not checkpoint.endswith('.flax_model'):
            raise ValueError('the YGOEnv RL-challenge exam needs a frozen absolute opponent .flax_model checkpoint path')
    elif checkpoint is not None:
        raise ValueError('a non-pretrained YGOEnv exam carries no opponent checkpoint')
    if value['max_options'] != 24 or value['n_history_actions'] != 32:
        raise ValueError('preserve the native YGOEnv decision/tensor settings')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native YGOEnv decision budget without an extra cap')
    if value['capabilities']['action_mode'] != 'text' or value['capabilities']['images']:
        raise ValueError('YGOEnv uses a textual option index and state observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported YGOEnv source')
