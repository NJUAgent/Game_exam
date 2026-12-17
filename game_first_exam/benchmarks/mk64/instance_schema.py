"""Trusted Mario Kart 64 configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'mk64'
FIELDS = {'course', 'character', 'race_mode', 'target_time_s', 'native_max_steps',
          'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'lap', 'max_lap', 'race_finished', 'elapsed_seconds', 'target_time_s'}
PROFILES = {'image-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (course, native frame budget at 60 fps, target time in seconds or None)
# The game-time limits 120/300/180 s are the exam table's budgets; target_time_s=150
# is a calibration placeholder (the exam says "calibrate the target time on the real game").
TASKS = {
    'luigi-lap1': ('LuigiRaceway', 120 * 60, None),
    'luigi-3laps': ('LuigiRaceway', 300 * 60, None),
    'luigi-target': ('LuigiRaceway', 180 * 60, 150),
}
ENGINE_VERSIONS = {'gym': '0.25.2', 'numpy': '1.26.4', 'Pillow': '11.1.0'}
ENGINE_COMMIT = '61228ff1d028f0eaf7215bd4446aee6ff7883951'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported Mario Kart 64 family')
    course, budget, target = TASKS[family]
    if value['course'] != course or value['native_max_steps'] != budget:
        raise ValueError('unsupported Mario Kart 64 family/defaults')
    if value['character'] not in ('mario', 'luigi', 'peach', 'toad', 'yoshi', 'd.k.', 'wario', 'bowser'):
        raise ValueError('unsupported Mario Kart 64 character')
    if value['race_mode'] != 'time_trial':
        raise ValueError('Mario Kart 64 exams run the native Time Trial mode')
    if family == 'luigi-target':
        if not isinstance(value['target_time_s'], (int, float)) or not 0 < value['target_time_s'] < budget / 60.0:
            raise ValueError('the target-time exam needs a frozen target time inside its game-time budget')
    elif value['target_time_s'] is not None:
        raise ValueError('a non-target Mario Kart 64 exam carries no target_time_s')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native frame budget without an extra action cap')
    if value['capabilities']['action_mode'] != 'enum' or not value['capabilities']['images']:
        raise ValueError('Mario Kart 64 uses the discrete controller enum and image observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported Mario Kart 64 source')
