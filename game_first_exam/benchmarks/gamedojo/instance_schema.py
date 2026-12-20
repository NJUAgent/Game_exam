"""Trusted GameDojo configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'gamedojo'
FIELDS = {'engine_versions', 'engine_patch', 'case_id', 'difficulty', 'time_mode', 'obs_mode', 'action_mode', 'native_max_steps'}
METRICS = {'win', 'boss_damage', 'outcome', 'seconds', 'player_hp'}
PROFILES = {'rgb-854x480-v1'}
REDUCERS = {('family_macro', '1.0.0')}

CASES = {
    '2d/needle_warden': 'hollowknight',
    '2d/iron_bulwark': 'hollowknight',
    '2d/hollow_vessel': 'hollowknight',
    '2d/sickle_sisters': 'hollowknight',
    '2d/pale_vessel': 'hollowknight',
    'kirby/whispy_woods': 'kirby',
    'kirby/kracko': 'kirby',
    'kirby/king_dedede': 'kirby',
    '2d/lumen_moth': 'hollowknight',
    'terraria/king_slime': 'terraria',
    'terraria/eye_of_cthulhu': 'terraria',
    'terraria/skeletron': 'terraria',
    'terraria/eater_of_worlds': 'terraria',
}

TIME_MODES = ('paused', 'virtual_rt', 'wallclock_rt')
ACTION_MODES = ('compact', 'keymouse')


def validate(value):
    validate_engine_versions(value['engine_versions'], {
        'gymnasium': '1.4.0', 'numpy': '2.5.4', 'Pillow': '13.0.0', 'playwright': '1.65.0',
    })
    if value['engine_patch'] is not None:
        raise ValueError('unsupported GameDojo engine patch')
    if value['case_id'] not in CASES or value['family'] != CASES[value['case_id']]:
        raise ValueError('unknown GameDojo case')
    if value['obs_mode'] != 'rgb':
        raise ValueError('unsupported observation mode')
    if value['time_mode'] not in TIME_MODES:
        raise ValueError('unsupported time mode')
    if value['action_mode'] not in ACTION_MODES:
        raise ValueError('unsupported action mode')
    if not 0 <= value['difficulty'] <= 1:
        raise ValueError('difficulty must be in [0, 1]')
    if type(value['native_max_steps']) is not int or value['native_max_steps'] <= 0:
        raise ValueError('invalid native max steps')
