"""Trusted Pyleste configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'pyleste'
FIELDS = {'level_id', 'custom_map', 'early_stop_policy', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_frames', 'exam_frame_limit', 'outcome',
           'room_source', 'start_level_id', 'final_level_id', 'delay_restart', 'exit_frames'}
PROFILES = {'map-state-v2'}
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
    if type(value['level_id']) is not int or type(value['max_steps']) is not int:
        raise ValueError('Pyleste room and frame limit must be integers')
    if value['capabilities']['native_truncation']:
        raise ValueError('the emulator has no native frame cutoff')
    if value['metric_spec']['primary'] != 'completion_score':
        raise ValueError('Pyleste grades single-room completion')
    if family not in TASKS or (value['level_id'], value['max_steps']) != TASKS[family]:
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
    if value['early_stop_policy'] != 'pyleste-one-room-one-life-v1':
        raise ValueError('unsupported Pyleste exam stop policy')
    if value['capabilities']['action_mode'] != 'enum' or value['capabilities']['images']:
        raise ValueError('Pyleste uses the combined-button enum and state observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported Pyleste source')
