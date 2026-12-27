"""Trusted CREATE configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'create'
FIELDS = {'early_stop_policy', 'native_env_id', 'native_max_steps', 'tool_profile', 'require_target_hit', 'min_tools',
          'required_marker_goals', 'required_target_goals', 'require_chain_order',
          'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'goal_hit', 'target_hit', 'marker_hit_target', 'placed_tools', 'min_tools',
           'marker_goal_hits', 'target_goal_hits', 'marker_goals_required',
           'target_goals_required', 'chain_order_ok', 'invalid_actions', 'blocked_actions',
           'goal_hit_step', 'target_hit_step', 'marker_goal_step', 'target_goal_step',
           'native_done'}
PROFILES = {'image-v1'}
REDUCERS = {('family_macro', '1.0.0')}
TASKS = {
    'push-easy': ('CreateLevelPush_Det-v0', 15, 1, 0, 0, False),
    'cannon-medium': ('CreateLevelCannon_Det-v0', 20, 2, 0, 0, False),
    'seesaw-hard': ('CreateLevelSeesaw_Det-v0', 30, 2, 0, 0, False),
    'chain-expert': ('CreateLevelChainExam_Det-v0', 25, 2, 1, 1, True),
}
ENGINE_VERSIONS = {'gym': '0.15.3', 'pymunk': '5.5.0', 'pygame': '2.5.2',
                   'numpy': '1.26.4', 'Pillow': '11.1.0',
                   'opencv-python-headless': '4.10.0.84'}
ENGINE_COMMIT = '8d180cbdca01f4561655b889e82325a387afbeb6'
TOOL_PROFILE = 'curated-v1'


def validate(value):
    if value['metric_spec'] != {'primary': 'completion_score', 'reducer': 'family_macro',
                                'reducer_version': '1.0.0', 'success_label': 'exam_objective_met'}:
        raise ValueError('unsupported scoring profile')
    if value['early_stop_policy'] != 'first_goal':
        raise ValueError('unsupported CREATE stopping condition')
    if type(value['require_target_hit']) is not bool or type(value['require_chain_order']) is not bool:
        raise ValueError('expected boolean objective settings')
    for field in ('min_tools', 'required_marker_goals', 'required_target_goals'):
        if type(value[field]) is not int:
            raise ValueError('non-integer CREATE objective')
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported CREATE family')
    env_id, budget, min_tools, marker_goals, target_goals, chain_order = TASKS[family]
    if value['native_env_id'] != env_id:
        raise ValueError('unsupported CREATE native level')
    if type(value['native_max_steps']) is not int or value['native_max_steps'] != budget:
        raise ValueError('unsupported CREATE step budget')
    if value['tool_profile'] != TOOL_PROFILE:
        raise ValueError('unsupported CREATE tool profile')
    if (value['require_target_hit'], value['min_tools'], value['required_marker_goals'],
            value['required_target_goals'], value['require_chain_order']) != (
            True, min_tools, marker_goals, target_goals, chain_order):
        raise ValueError('unsupported CREATE validator settings')
    if value['max_steps'] != budget:
        raise ValueError('public action limit must match the exam budget')
    if (value['capabilities']['action_mode'] != 'text' or not value['capabilities']['images']
            or value['capabilities']['native_truncation']):
        raise ValueError('CREATE uses image observations and textual tool placements')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported CREATE source')
