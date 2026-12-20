"""Trusted The Incredible Machine configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'timdos'
FIELDS = {'game_id', 'checkpoints', 'engine_versions'}
METRICS = {'progress', 'checkpoints', 'total_checkpoints', 'won', 'steps'}
PROFILES = {'rgb-canvas-v1'}
REDUCERS = {('family_macro', '1.0.0')}

CASES = {
    'incredible-machine': 'puzzle',
}


def validate(value):
    validate_engine_versions(value['engine_versions'], {
        'playwright': '1.55.0', 'Pillow': '13.0.0', 'numpy': '2.5.5',
    })
    if value['game_id'] not in CASES or value['family'] != CASES[value['game_id']]:
        raise ValueError('unknown The Incredible Machine game')
    valid = {'incredible-machine': (1, 2, 4)}
    if type(value['checkpoints']) is not int or value['checkpoints'] not in valid[value['game_id']]:
        raise ValueError('invalid checkpoint count')
