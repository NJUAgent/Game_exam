"""Trusted DSLE configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'dsle'
FIELDS = {'boss', 'difficulty', 'obs_mode', 'action_ms', 'runtime', 'native_instance',
          'socket_path', 'token_file', 'native_max_steps', 'engine_versions', 'engine_commit'}
METRICS = {'completion_score', 'native_return', 'boss_damage_fraction'}
PROFILES = {'image-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# (boss, scenario save, family) -> the frozen native action limit at action_ms=250:
# 480 accepted actions = 120 s of game time, 1200 = 300 s. Phase-1 exam set: the
# three Asylum Demon exams (Taurus Demon / Ornstein & Smough exams are planned,
# not frozen yet).
TASKS = {
    ('asylum_demon', 'boosted', 'asylum-25pct'): 480,
    ('asylum_demon', 'boosted', 'asylum-kill'): 1200,
    ('asylum_demon', 'standard', 'asylum-stock'): 1200,
}
RUNTIMES = {'external', 'local'}
ENGINE_VERSIONS = {'dsle': '0.1.0', 'gymnasium': '1.1.1', 'numpy': '1.26.4'}
ENGINE_COMMIT = '8bab89534253bd6d6c4fd894eb9414d8c2ab31d9'


def validate(value):
    key = (value['boss'], value['difficulty'], value['family'])
    if key not in TASKS or value['native_max_steps'] != TASKS[key]:
        raise ValueError('unsupported DSLE boss/family/defaults')
    if value['obs_mode'] != 'grayscale' or value['action_ms'] != 250:
        raise ValueError('preserve the native DSLE observation and action cadence')
    if value['runtime'] not in RUNTIMES:
        raise ValueError('unsupported DSLE runtime mode')
    if value['runtime'] == 'external':
        for name in ('socket_path', 'token_file'):
            if not isinstance(value[name], str) or not value[name].startswith('/'):
                raise ValueError(f'external DSLE runtime requires an absolute {name}')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native DSLE action limit without an extra cap')
    if value['capabilities']['action_mode'] != 'enum' or not value['capabilities']['images']:
        raise ValueError('DSLE uses the discrete action enum and image observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported DSLE source')
