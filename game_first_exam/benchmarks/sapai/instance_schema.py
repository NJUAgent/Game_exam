"""Trusted SAPAI Gym configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'sapai'
FIELDS = {'early_stop_policy', 'opponent', 'opponent_seed', 'target_wins', 'max_losses', 'runs', 'runs_required',
          'run_seeds', 'native_max_steps', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'wins', 'lives', 'turn', 'target_wins', 'losses', 'max_losses',
           'runs_played', 'runs_total', 'runs_won', 'runs_required_success', 'native_done'}
PROFILES = {'state-json-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (total action budget, target wins, opponent generator, max losses, runs, runs required, run seeds)
TASKS = {
    'team-building': (100, 1, 'random', None, 1, 1, None),
    'arena-5wins': (500, 5, 'biggest_numbers_horizontal', None, 1, 1, None),
    'arena-10wins': (1000, 10, 'biggest_numbers_horizontal', 2, 1, 1, None),
    'multi-seed-10wins': (5000, 10, 'biggest_numbers_horizontal', None, 5, 4, [2, 7, 11, 16, 20]),
}
ENGINE_VERSIONS = {'gym': '0.26.2', 'numpy': '1.26.4'}
ENGINE_COMMIT = 'e4c2496ded1f4f79cba1de9d10f2e7aaea11829a'


def validate(value):
    if value['early_stop_policy'] != 'target_or_loss_limit':
        raise ValueError('unsupported SAPAI early stop')
    for key in ('runs', 'runs_required', 'target_wins', 'native_max_steps'):
        if type(value[key]) is not int:
            raise ValueError('invalid SAPAI count: ' + key)
    if value['metric_spec']['primary'] != 'completion_score':
        raise ValueError('rank by completed objectives only')
    if value['capabilities'] != dict(images=False, action_mode='text',
                                     timing='action-stepped', native_truncation=True):
        raise ValueError('unsupported game interface')
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported SAPAI Gym family')
    budget, target, opponent, max_losses, runs, runs_required, run_seeds = TASKS[family]
    if (value['native_max_steps'], value['target_wins'], value['opponent']) != (budget, target, opponent):
        raise ValueError('unsupported SAPAI Gym family/defaults')
    if value['max_losses'] != max_losses or type(value['max_losses']) not in (int, type(None)):
        raise ValueError('unsupported SAPAI Gym loss limit')
    if value['runs'] != runs or value['runs_required'] != runs_required:
        raise ValueError('unsupported SAPAI Gym run plan')
    if value['run_seeds'] != run_seeds:
        raise ValueError('unsupported SAPAI Gym run seeds')
    if runs > 1 and value['native_max_steps'] != 1000 * runs:
        raise ValueError('SAPAI Gym multi-run exams keep the 1000-action per-run budget')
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
