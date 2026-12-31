"""Frozen native Neural MMO 2.1 minigames, isolated from the 2.0 suite."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'nmmo_minigames'
FIELDS = {'engine_versions', 'upstream_commit', 'world_profile', 'opponent', 'control_profile'}
METRICS = {'task_score'}
PROFILES = {'native-team-v1'}
REDUCERS = {('family_macro', '1.0.0')}
COMMIT = '98b6bbdaa4aaa0c2b7d999738844807e7d73bd7c'
VERSIONS = {'nmmo': '2.1.2', 'numpy': '1.23.3', 'scipy': '1.10.0',
            'gymnasium': '0.29.1', 'pettingzoo': '1.24.1'}
FAMILIES = {'team-battle', 'protect-the-king', 'race-to-center', 'king-of-the-hill', 'sandwich'}


def validate(value):
    validate_engine_versions(value['engine_versions'], VERSIONS)
    if value['upstream_commit'] != COMMIT or value['world_profile'] != 'mini-64-v1':
        raise ValueError('unsupported minigame source/world')
    if value['env_id'] != 'NeuralMMO-2.1-Minigames' or value['family'] not in FAMILIES:
        raise ValueError('unsupported native minigame')
    opponent = 'upstream-random-v1' if value['family'] == 'sandwich' else 'upstream-melee-v1'
    if value['opponent'] != opponent or value['max_steps'] != 1024:
        raise ValueError('unsupported population or horizon')
    control = 'single-seat-v1' if value['family'] == 'race-to-center' else 'whole-team-v1'
    if value['control_profile'] != control:
        raise ValueError('unsupported controller')
    if value['capabilities'] != {'images': False, 'action_mode': 'text',
                                  'timing': 'action-stepped', 'native_truncation': True}:
        raise ValueError('unsupported capabilities')
    if value['metric_spec'] != {'primary': 'task_score', 'reducer': 'family_macro',
                              'reducer_version': '1.0.0', 'success_label': 'native_game_win'}:
        raise ValueError('unsupported metrics')
