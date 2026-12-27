"""Trusted CREATE configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'create'
FIELDS = {'native_env_id', 'native_max_steps', 'tool_profile', 'require_chain_order',
          'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'goal_hit', 'target_hit', 'marker_hit_target', 'placed_tools',
           'marker_goal_hits', 'target_goal_hits', 'chain_order_ok',
           'invalid_actions', 'blocked_actions', 'goal_hit_step', 'target_hit_step',
           'marker_goal_step', 'target_goal_step', 'native_done'}
PROFILES = {'image-v1'}
REDUCERS = {('family_macro', '1.0.0')}
TASKS = {
    'push-easy': ('CreateLevelPush_Det-v0', 0),
    'cannon-medium': ('CreateLevelCannon_Det-v0', 1),
    'seesaw-hard': ('CreateLevelSeesaw_Det-v0', 2),
    'chain-expert': ('CreateLevelChainExam_Det-v0', 3),
}
ENGINE_VERSIONS = {'gym': '0.15.3', 'pymunk': '5.5.0', 'pygame': '2.5.2',
                   'numpy': '1.26.4', 'Pillow': '11.1.0',
                   'opencv-python-headless': '4.10.0.84'}
ENGINE_COMMIT = '8d180cbdca01f4561655b889e82325a387afbeb6'
TOOL_PROFILE = 'full-clean-train-40'


def validate(value):
    if value['metric_spec'] != {'primary': 'completion_score', 'reducer': 'family_macro',
                                'reducer_version': '1.0.0', 'success_label': 'exam_objective_met'}:
        raise ValueError('unsupported scoring profile')
    family = value['family']
    if TASKS.get(family) != (value['native_env_id'], value['seed']):
        raise ValueError('unsupported CREATE native level or inventory seed')
    if value['require_chain_order'] is not (family == 'chain-expert'):
        raise ValueError('only the Chain exam requires ordered subgoals')
    if type(value['native_max_steps']) is not int or value['native_max_steps'] != 31:
        raise ValueError('CREATE stops when episode_len exceeds 30')
    if value['max_steps'] is not None:
        raise ValueError('no extra public action cap is allowed')
    if value['tool_profile'] != TOOL_PROFILE:
        raise ValueError('unsupported CREATE tool profile')
    if (value['capabilities']['action_mode'] != 'text' or not value['capabilities']['images']
            or value['capabilities']['native_truncation']):
        raise ValueError('CREATE uses image observations and textual tool placements')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported CREATE source')
