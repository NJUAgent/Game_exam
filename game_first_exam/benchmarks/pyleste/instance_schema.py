"""Trusted Pyleste configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'pyleste'
FIELDS = {'level_id', 'custom_map', 'native_max_steps', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_frames', 'native_max_frames', 'outcome'}
PROFILES = {'map-state-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (native level id, frozen frame budget at 30 frames/s of game time)
TASKS = {
    'room-100m': (0, 900),
    'room-2100m': (20, 600),
    'custom-tower': (0, 900),
    'custom-spire': (0, 300),
}
CUSTOM_FAMILIES = {'custom-tower', 'custom-spire'}
TILE_CHARS = set('w^v<>bcsp.')
ENGINE_VERSIONS = {'pillow': '10.4.0'}
ENGINE_COMMIT = 'db213e980908fb69c9ba7ddd3d4f215a450bc50f'


def validate(value):
    family = value['family']
    if family not in TASKS or (value['level_id'], value['native_max_steps']) != TASKS[family]:
        raise ValueError('unsupported Pyleste family/defaults')
    custom = value['custom_map']
    if family in CUSTOM_FAMILIES:
        if not isinstance(custom, str):
            raise ValueError('a custom Pyleste exam requires its frozen custom_map')
        tiles = custom.replace('\n', '').replace(' ', '').lower()
        if len(tiles) != 256 or set(tiles) - TILE_CHARS or tiles.count('p') != 1:
            raise ValueError('invalid custom Pyleste room map')
    elif custom is not None:
        raise ValueError('a native Pyleste exam carries no custom_map')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native frame budget without an extra action cap')
    if value['capabilities']['action_mode'] != 'enum' or value['capabilities']['images']:
        raise ValueError('Pyleste uses the combined-button enum and state observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported Pyleste source')
