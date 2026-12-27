"""Trusted YGOEnv configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'ygoenv'
FIELDS = {'native_env_id', 'deck1', 'deck2', 'opponent', 'opponent_checkpoint',
          'max_options', 'n_history_actions', 'play_mode',
          'duel_seeds', 'duel_decks', 'duels_total', 'duels_required', 'phase_max_steps',
          'native_max_steps', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'final_reward', 'winner', 'win_reason', 'native_done',
           'duels_played', 'duels_total', 'duels_won', 'duels_required'}
PROFILES = {'state-json-v1'}
REDUCERS = {('family_macro', '1.0.0')}
CHECKPOINT = '/srv/ygo-agent/checkpoints/0546_22750M.flax_model'
# family -> (per-duel budget, total budget, play_mode, opponent, duels_total, duels_required,
#            duel_seeds, duel_decks, deck1, deck2)
TASKS = {
    'blue-eyes': (1000, 1000, 'random', 'random', 1, 1, None, None, 'BlueEyes', 'BlueEyes'),
    'mirror-match': (1500, 1500, 'bot', 'rule', 1, 1, None, None, 'BlueEyes', 'BlueEyes'),
    'rl-best-of-5': (2000, 10000, 'self', 'pretrained', 5, 3, [11, 22, 33, 44, 55], None, 'BlueEyes', 'BlueEyes'),
    'rl-three-decks': (2000, 6000, 'self', 'pretrained', 3, 3, [7, 19, 31],
                       ['Hero', 'SkyStrikerAce', 'Eld'], 'BlueEyes', 'BlueEyes'),
}
ENGINE_VERSIONS = {'gym': '0.26.2', 'gymnasium': '1.1.1', 'numpy': '1.26.4', 'jax': '0.4.28', 'flax': '0.8.4'}
ENGINE_COMMIT = 'dbf5142d49aab2e6beb4150788d4fffec39ae3e5'


def validate(value):
    for key in ('phase_max_steps', 'duels_total', 'duels_required', 'native_max_steps',
                'n_history_actions', 'max_options'):
        if type(value[key]) is not int:
            raise ValueError('invalid YGOEnv count: ' + key)
    if value['metric_spec']['primary'] != 'completion_score':
        raise ValueError('rank by completed objectives only')
    if value['capabilities'] != dict(images=False, action_mode='text',
                                     timing='action-stepped', native_truncation=True):
        raise ValueError('unsupported game interface')
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported YGOEnv family')
    (phase_budget, total_budget, play_mode, opponent, duels, required,
     seeds, decks, deck1, deck2) = TASKS[family]
    if (value['phase_max_steps'], value['native_max_steps'], value['play_mode'], value['opponent']) != (
            phase_budget, total_budget, play_mode, opponent):
        raise ValueError('unsupported YGOEnv family/defaults')
    if value['duels_total'] != duels or value['duels_required'] != required:
        raise ValueError('unsupported YGOEnv duel plan')
    if value['duel_seeds'] != seeds:
        raise ValueError('unsupported YGOEnv duel seeds')
    if value['duel_decks'] != decks:
        raise ValueError('unsupported YGOEnv duel decks')
    if value['native_max_steps'] != phase_budget * duels:
        raise ValueError('inconsistent YGOEnv total decision budget')
    if value['native_env_id'] != 'YGOPro-v1':
        raise ValueError('unsupported YGOEnv native env id')
    for name in ('deck1', 'deck2'):
        deck = value[name]
        if not isinstance(deck, str) or not deck or not all(c.isascii() and (c.isalnum() or c in '_-') for c in deck):
            raise ValueError(f'YGOEnv requires a frozen native deck name for {name}')
    if (value['deck1'], value['deck2']) != (deck1, deck2):
        raise ValueError('YGOEnv default deck pair disagrees with the family')
    if decks is not None:
        if len(decks) != duels or len(set(decks)) != duels:
            raise ValueError('YGOEnv duel decks must be distinct and match the duel count')
        for deck in decks:
            if not isinstance(deck, str) or not deck:
                raise ValueError('invalid YGOEnv duel deck name')
    checkpoint = value['opponent_checkpoint']
    if opponent == 'pretrained':
        if checkpoint != CHECKPOINT:
            raise ValueError('the YGOEnv pretrained exams need the frozen absolute opponent .flax_model checkpoint path')
    elif checkpoint is not None:
        raise ValueError('a non-pretrained YGOEnv exam carries no opponent checkpoint')
    if seeds is not None:
        if not isinstance(seeds, list) or len(seeds) != duels or any(type(x) is not int or not 0 <= x < 100000 for x in seeds):
            raise ValueError('invalid YGOEnv duel seeds')
    if value['max_options'] != 24 or value['n_history_actions'] != 32:
        raise ValueError('preserve the native YGOEnv decision/tensor settings')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native YGOEnv decision budget without an extra cap')
    if value['capabilities']['action_mode'] != 'text' or value['capabilities']['images']:
        raise ValueError('YGOEnv uses a textual option index and state observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported YGOEnv source')
