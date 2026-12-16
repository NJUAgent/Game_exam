"""Trusted SAPAI Gym configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'sapai'
FIELDS = {'opponent', 'opponent_seed', 'target_wins', 'native_max_steps',
          'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'wins', 'lives', 'turn', 'target_wins', 'native_done'}
PROFILES = {'state-json-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (native action budget, frozen target wins, frozen opponent generator)
TASKS = {
    'team-building': (100, 1, 'random'),
    'arena-5wins': (500, 5, 'biggest_numbers_horizontal'),
    'arena-10wins': (1000, 10, 'biggest_numbers_horizontal'),
}
ENGINE_VERSIONS = {'gym': '0.26.2', 'numpy': '1.26.4'}
ENGINE_COMMIT = 'e4c2496ded1f4f79cba1de9d10f2e7aaea11829a'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported SAPAI Gym family')
    budget, target, opponent = TASKS[family]
    if (value['native_max_steps'], value['target_wins'], value['opponent']) != (budget, target, opponent):
        raise ValueError('unsupported SAPAI Gym family/defaults')
    seed = value['opponent_seed']
    if type(seed) is not int or not 0 <= seed < 100000:
        raise ValueError('SAPAI Gym requires a frozen opponent seed')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native SAPAI action limit without an extra cap')
    if value['capabilities']['action_mode'] != 'text' or value['capabilities']['images']:
        raise ValueError('SAPAI Gym uses a textual action index and state observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported SAPAI source')
