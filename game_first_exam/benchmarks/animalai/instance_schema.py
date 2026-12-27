"""Trusted Animal-AI configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'animalai'
FIELDS = {'native_env_id', 'native_max_steps', 'camera_resolution', 'use_rays',
          'goal_reward_threshold', 'bad_reward_threshold', 'min_elevation',
          'require_button', 'require_checkpoint', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'goal_collected', 'bad_collected', 'goal_step', 'bad_step',
           'button_reached', 'button_step', 'checkpoint_passed', 'checkpoint_step',
           'max_elevation', 'min_elevation', 'goal_reward_threshold', 'bad_reward_threshold',
           'min_reward', 'health', 'native_done', 'native_terminated', 'native_truncated'}
PROFILES = {'image-v1'}
REDUCERS = {('family_macro', '1.0.0')}
TASKS = {
    'goal-easy': ('AnimalAI-v4.4.0', 500, None, False, False),
    'ramp-medium': ('AnimalAI-v4.4.0', 800, 1.2, False, False),
    'detour-hard': ('AnimalAI-v4.4.0', 1000, None, False, True),
    'button-expert': ('AnimalAI-v4.4.0', 1500, None, True, False),
}
ENGINE_VERSIONS = {'animalai': '6.2.0', 'mlagents-envs-aai': '1.0.0',
                   'numpy': '2.5.5', 'Pillow': '13.0.0'}
ENGINE_COMMIT = 'a6404f8211379eaf9ad19b44b17944354986079c'


def validate(value):
    if value['metric_spec'] != {'primary': 'completion_score', 'reducer': 'family_macro',
                                'reducer_version': '1.0.0', 'success_label': 'exam_objective_met'}:
        raise ValueError('unsupported scoring profile')
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported Animal-AI family')
    env_id, budget, elevation, button, checkpoint = TASKS[family]
    if value['native_env_id'] != env_id:
        raise ValueError('unsupported Animal-AI native environment')
    if type(value['native_max_steps']) is not int or value['native_max_steps'] != budget:
        raise ValueError('unsupported Animal-AI decision budget')
    if type(value['require_button']) is not bool or type(value['require_checkpoint']) is not bool:
        raise ValueError('expected boolean objective settings')
    if value['camera_resolution'] != 84 or value['use_rays'] is not True:
        raise ValueError('unsupported Animal-AI observation settings')
    if (value['goal_reward_threshold'], value['bad_reward_threshold']) != (0.5, -0.5):
        raise ValueError('unsupported Animal-AI reward thresholds')
    if (value['min_elevation'], value['require_button'], value['require_checkpoint']) != (elevation, button, checkpoint):
        raise ValueError('unsupported Animal-AI validator settings')
    if value['max_steps'] != budget:
        raise ValueError('public action limit must match the exam budget')
    if value['capabilities']['action_mode'] != 'enum' or not value['capabilities']['images']:
        raise ValueError('Animal-AI uses image observations and discrete actions')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported Animal-AI source')
