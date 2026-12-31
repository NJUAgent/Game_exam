"""Trusted Evolution Gym configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'evogym'
FIELDS = {'early_stop_policy', 'native_env_id', 'native_max_steps', 'body_profile', 'target_x',
          'target_height', 'min_height', 'hold_steps', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'action_dim', 'robot_com_x', 'robot_com_y', 'max_com_x', 'max_com_y',
           'min_com_y', 'target_x', 'target_height', 'min_height', 'hold_steps',
           'package_x', 'package_y', 'hold_streak', 'best_hold_streak', 'descended',
           'native_done', 'native_terminated', 'native_truncated', 'support_window', 'crossing', 'catch_samples'}
PROFILES = {'state-json-v1'}
REDUCERS = {('family_macro', '1.0.0')}
TASKS = {
    'walker-easy': ('Walker-v0', 500, 'body2x3', 0.40, None, None, None),
    'catcher-medium': ('Catcher-v0', 400, 'tray6x6', 2.70, None, 0.5, 50),
    'platformjumper-hard': ('PlatformJumper-v0', 1000, 'jumper3x3', 2.35, None, 0.8, 20),
    'climber-expert': ('Climber-v2', 1000, 'climber5x5', None, 1.3, 0.95, 30),
}
ENGINE_VERSIONS = {'gymnasium': '1.4.0', 'numpy': '1.26.4', 'evogym': '2.0.0', 'Pillow': '11.1.0'}
ENGINE_COMMIT = 'f63c649c688adda1accad5f86731aad96606388a'
BODY_DIMS = {'body2x3': 3, 'tray6x6': 12, 'jumper3x3': 7, 'climber5x5': 25}


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported EvoGym family')
    env_id, budget, body, tx, th, mh, hs = TASKS[family]
    if value['native_env_id'] != env_id:
        raise ValueError('unsupported EvoGym native env')
    if type(value['native_max_steps']) is not int or value['native_max_steps'] != budget:
        raise ValueError('unsupported EvoGym step budget')
    if value['body_profile'] != body:
        raise ValueError('unsupported EvoGym robot body')
    if (value['target_x'], value['target_height'], value['min_height'], value['hold_steps']) != (tx, th, mh, hs):
        raise ValueError('unsupported EvoGym thresholds')
    if value['max_steps'] != budget or value['early_stop_policy'] != 'objective_reached':
        raise ValueError('unsupported EvoGym exam limit or early stop policy')
    if value['capabilities']['native_truncation'] is not True:
        raise ValueError('EvoGym reports native Gymnasium truncation')
    if value['capabilities']['action_mode'] != 'text' or value['capabilities']['images']:
        raise ValueError('EvoGym uses a textual continuous action vector and numeric observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported EvoGym source')
