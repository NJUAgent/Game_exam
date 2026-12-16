"""Trusted PokeRL configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'pokerl'
FIELDS = {'training_mode', 'rom_path', 'frame_stack', 'native_max_steps', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'map_id', 'in_grass', 'in_battle', 'battle_seen'}
PROFILES = {'image-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (native training_mode, frozen native step budget)
TASKS = {
    'house-exit': ('house_exit', 200),
    'pallet-town': ('exploration', 500),
    'rival-battle': ('battle', 500),
}
ENGINE_VERSIONS = {'gymnasium': '1.1.1', 'numpy': '1.26.4', 'Pillow': '11.1.0', 'pyboy': '2.6.1'}
ENGINE_COMMIT = '7a6710d2cc1214e6cd606a9fc984ce789de32d2e'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported PokeRL family')
    mode, budget = TASKS[family]
    if value['training_mode'] != mode or value['native_max_steps'] != budget:
        raise ValueError('unsupported PokeRL family/defaults')
    if value['frame_stack'] != 4:
        raise ValueError('preserve the native PokeRL frame stack')
    rom = value['rom_path']
    if not isinstance(rom, str) or not rom.startswith('/') or not rom.endswith('.gb'):
        raise ValueError('PokeRL requires a frozen absolute ROM path (.gb)')
    if value['max_steps'] is not None:
        raise ValueError('preserve the native PokeRL action limit without an extra cap')
    if value['capabilities']['action_mode'] != 'enum' or not value['capabilities']['images']:
        raise ValueError('PokeRL uses the discrete action enum and image observations')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported PokeRL source')
