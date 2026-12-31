"""Trusted FootsiesGym configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'footsies'
FIELDS = {'opponent', 'opponents', 'phase_max_steps', 'wins_required', 'hide_opponent',
          'backend', 'frame_skip', 'action_delay', 'agent_id',
          'native_max_steps', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'p1_reward', 'p2_reward', 'phases_played', 'phases_total', 'phases_won',
           'phase_results', 'phases_terminated', 'wins_required', 'winner', 'native_done'}
PROFILES = {'state-json-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (total step budget, opponent, opponents, wins required, hide opponent)
TASKS = {
    'random-fight': (4000, 'random', None, 1, False),
    'attack-fsm': (4000, 'fsm_attack', None, 1, False),
    'three-opponents': (12000, 'sequence', ['fsm_attack', 'fsm_defend', 'counter'], 3, True),
    'five-strong-games': (20000, 'sequence', ['strong'] * 5, 4, False),
}
ENGINE_VERSIONS = {'footsies-gym': '1.2.0', 'numpy': '1.26.4'}
ENGINE_COMMIT = 'f0c36a81686b409a427e05ced0098ed5c65b78ad'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported FootsiesGym family')
    budget, opponent, opponents, wins_required, hide_opponent = TASKS[family]
    if value['native_max_steps'] != budget or value['opponent'] != opponent:
        raise ValueError('unsupported FootsiesGym family/defaults')
    if value['opponents'] != opponents:
        raise ValueError('unsupported FootsiesGym phase plan')
    if value['phase_max_steps'] != 4000:
        raise ValueError('FootsiesGym keeps the 4000-step per-game budget')
    games = len(opponents) if opponents else 1
    if value['native_max_steps'] != value['phase_max_steps'] * games:
        raise ValueError('inconsistent FootsiesGym total step budget')
    if value['wins_required'] != wins_required or type(value['wins_required']) is not int:
        raise ValueError('unsupported FootsiesGym win requirement')
    if value['hide_opponent'] is not hide_opponent:
        raise ValueError('unsupported FootsiesGym opponent disclosure')
    if value['backend'] != 'c':
        raise ValueError('FootsiesGym exams run the bit-identical native C backend')
    if value['frame_skip'] != 4 or value['action_delay'] != 8:
        raise ValueError('preserve the native FootsiesGym frame-skip and action-delay settings')
    if value['agent_id'] != 'p1':
        raise ValueError('FootsiesGym exams control seat p1')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native FootsiesGym step budget without an extra cap')
    if value['capabilities']['action_mode'] != 'enum' or value['capabilities']['images']:
        raise ValueError('FootsiesGym uses the discrete action enum and state observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported FootsiesGym source')
