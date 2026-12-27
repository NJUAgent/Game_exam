"""Trusted PokeRL configuration; no native engine imports."""
from config_schema import validate_engine_versions

SCHEMA_VERSION = '1.0.0'
BENCHMARK = 'pokerl'
FIELDS = {'early_stop_policy', 'training_mode', 'rom_path', 'frame_stack', 'runs', 'per_run_steps',
          'native_max_steps', 'engine_versions', 'engine_commit'}
METRICS = {'success', 'completion_score', 'native_steps', 'native_max_steps', 'native_return',
           'map_id', 'player_x', 'player_y', 'in_grass', 'in_battle', 'battle_seen',
           'battle_hp_at_end', 'start_map_id', 'visited_route1', 'reached_viridian', 'party_alive',
           'starter', 'story_complete',
           'visited_outside', 'visited_lab', 'rival_battle_seen', 'rival_battle_won',
           'completed_runs', 'runs_played', 'runs_total', 'runs_complete', 'starters_mask', 'per_run_steps',
           'native_done'}
PROFILES = {'pokerl-screen-mask-stack-v1'}
REDUCERS = {('family_macro', '1.0.0')}
# family -> (training_mode, total exam step budget, runs, per-run budget, frozen ROM path)
TASKS = {
    'house-exit': ('house_exit', 200, 1, 200, '/srv/pokerl/roms/sequence1_house_exit/PokemonRed.gb'),
    'rival-battle': ('battle', 1000, 1, 1000, '/srv/pokerl/roms/sequence3_battle/PokemonRed.gb'),
    'story-run': (None, 3000, 1, 3000, '/srv/pokerl/roms/sequence1_house_exit/PokemonRed.gb'),
    'starter-sweep': (None, 9000, 3, 3000, '/srv/pokerl/roms/sequence1_house_exit/PokemonRed.gb'),
    'reach-viridian': (None, 1500, 1, 1500, '/srv/pokerl/roms/sequence4_pallet_town/PokemonRed.gb'),
}
ENGINE_VERSIONS = {'gymnasium': '1.1.1', 'numpy': '1.26.4', 'Pillow': '11.1.0', 'pyboy': '2.6.1'}
ENGINE_COMMIT = '7a6710d2cc1214e6cd606a9fc984ce789de32d2e'


def validate(value):
    family = value['family']
    if family not in TASKS:
        raise ValueError('unsupported PokeRL family')
    mode, budget, runs, per_run, rom = TASKS[family]
    for key in ('max_steps', 'native_max_steps', 'runs', 'per_run_steps', 'frame_stack'):
        if type(value[key]) is not int:
            raise ValueError('invalid PokeRL integer: ' + key)
    if (value['training_mode'], value['max_steps'], value['runs'], value['per_run_steps'],
            value['rom_path']) != (mode, budget, runs, per_run, rom):
        raise ValueError('unsupported PokeRL family/defaults')
    if value['max_steps'] != value['runs'] * value['per_run_steps']:
        raise ValueError('inconsistent PokeRL step budget')
    if value['frame_stack'] != 4:
        raise ValueError('preserve the native PokeRL frame stack')
    native_budget = {'house_exit': 2000, 'battle': 3000, None: 5000}[mode]
    if value['native_max_steps'] != native_budget:
        raise ValueError('incorrect PokeRL per-run training limit')
    if value['early_stop_policy'] != 'pokerl-exam-v1':
        raise ValueError('unsupported PokeRL exam stop rule')
    if value['capabilities']['action_mode'] != 'enum' or not value['capabilities']['images']:
        raise ValueError('PokeRL uses the image observation and discrete button actions')
    validate_engine_versions(value['engine_versions'], ENGINE_VERSIONS)
    if value['engine_commit'] != ENGINE_COMMIT:
        raise ValueError('unsupported PokeRL source')
