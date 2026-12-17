"""Trusted Mario Kart 64 configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'mk64'
FIELDS = {'course', 'courses', 'character', 'race_mode', 'target_time_s',
          'expert_reference_time_s', 'targets', 'native_max_steps',
          'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'lap', 'max_lap', 'race_finished', 'elapsed_seconds', 'target_time_s',
           'courses_played', 'courses_total', 'courses_won', 'native_done'}
PROFILES = {'image-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (course, native frame budget at 60 fps, target time, expert reference time,
#            hidden courses, per-course targets)
# The 120/300/180 s game-time limits are the exam table budgets. The target exam's
# target = 1.25 * expert reference time; 120 s / 150 s are calibration placeholders
# until a valid expert trajectory is recorded. The Expert courses/targets are hidden
# test tracks/limits frozen in the instance (placeholders until recorded).
TASKS = {
    'luigi-lap1': ('LuigiRaceway', 7200, None, None, None, None),
    'luigi-3laps': ('LuigiRaceway', 18000, None, None, None, None),
    'luigi-target': ('LuigiRaceway', 10800, 150.0, 120.0, None, None),
    'three-courses': (None, 54000, None, None,
                      ['MooMooFarm', 'KoopaTroopaBeach', 'RoyalRaceway'],
                      [180.0, 200.0, 220.0]),
}
ENGINE_VERSIONS = {'gym': '0.25.2', 'numpy': '1.26.4', 'Pillow': '11.1.0'}
ENGINE_COMMIT = '61228ff1d028f0eaf7215bd4446aee6ff7883951'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported Mario Kart 64 family')
    course, budget, target, reference, courses, targets = TASKS[family]
    if (value['course'], value['native_max_steps'], value['courses'], value['targets']) != (course, budget, courses, targets):
        raise ValueError('unsupported Mario Kart 64 family/defaults')
    if value['character'] not in ('mario', 'luigi', 'peach', 'toad', 'yoshi', 'd.k.', 'wario', 'bowser'):
        raise ValueError('unsupported Mario Kart 64 character')
    if value['race_mode'] != 'time_trial':
        raise ValueError('Mario Kart 64 exams run the native Time Trial mode')
    if family == 'luigi-target':
        ref = value['expert_reference_time_s']
        tgt = value['target_time_s']
        if type(ref) not in (int, float) or type(tgt) not in (int, float):
            raise ValueError('the target-time exam needs numeric expert reference and target times')
        if ref <= 0 or abs(tgt - 1.25 * ref) > 1e-9 or tgt >= budget / 60.0:
            raise ValueError('the target-time exam target must equal 1.25x the expert reference time inside the budget')
    elif value['target_time_s'] is not None or value['expert_reference_time_s'] is not None:
        raise ValueError('a non-target Mario Kart 64 exam carries no target/reference time')
    if family == 'three-courses':
        if len(courses) != 3 or len(set(courses)) != 3:
            raise ValueError('the Expert exam needs three distinct hidden courses')
        if len(targets) != 3 or any(type(t) not in (int, float) or not 0 < t < (budget // 3) / 60.0 for t in targets):
            raise ValueError('invalid hidden course time limits')
        if budget != 3 * 18000:
            raise ValueError('the Expert exam keeps the 300 s game-time budget per course')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native frame budget without an extra action cap')
    if value['capabilities']['action_mode'] != 'enum' or not value['capabilities']['images']:
        raise ValueError('Mario Kart 64 uses the discrete controller enum and image observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported Mario Kart 64 source')
