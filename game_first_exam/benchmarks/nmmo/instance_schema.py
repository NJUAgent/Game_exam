"""Fail-closed Neural MMO 2.0 frozen profiles; no native imports in preflight."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'nmmo'
FIELDS = {'engine_versions', 'upstream_commit', 'world_profile', 'opponent', 'target_distance'}
METRICS = {'task_score'}
PROFILES = {'native-seat-v1'}
REDUCERS = {('family_macro', '1.0.0')}
COMMIT = '685ea09d1cf24cbfd086b94c1041d7d071c10172'
VERSIONS = {'nmmo': '2.0.2', 'numpy': '1.23.3', 'scipy': '1.10.0',
            'gym': '0.23.0', 'pettingzoo': '1.24.3', 'vec-noise': '1.1.4'}


def validate(value):
    validate_engine_versions(value['engine_versions'], VERSIONS)
    if value['upstream_commit'] != COMMIT or value['world_profile'] != 'small-all-systems-v1':
        raise ValueError('unsupported Neural MMO source/world')
    if value['env_id'] != 'NeuralMMO-2.0-Small' or value['family'] not in {'survival', 'exploration'}:
        raise ValueError('unsupported Neural MMO task')
    target = value['target_distance']
    if type(target) is not int or target != (0 if value['family'] == 'survival' else 16):
        raise ValueError('unsupported native distance task')
    if value['opponent'] != 'upstream-melee-v1' or value['max_steps'] != 128:
        raise ValueError('unsupported population or budget')
    if value['capabilities'] != {'images': False, 'action_mode': 'text',
                                  'timing': 'action-stepped', 'native_truncation': False}:
        raise ValueError('unsupported Neural MMO capabilities')
    if value['metric_spec'] != {'primary': 'task_score', 'reducer': 'family_macro',
                              'reducer_version': '1.0.0', 'success_label': 'native_task_goal'}:
        raise ValueError('unsupported Neural MMO metrics')
