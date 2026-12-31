"""Preparatory configuration; only native-verified games may enter a frozen suite."""
from config_schema import validate_engine_versions
SCHEMA_VERSION='1.0.0'
BENCHMARK='puzzlejax'
FIELDS={'engine_commit','game','level_index','engine_versions'}
METRICS={'success','native_return'}
PROFILES={'official-ascii-rules-v1'}
REDUCERS={('family_macro','1.0.0')}
RECORD_PUBLIC_OBSERVATIONS=True
def validate(v):
 if v['engine_commit']!='7b46a9a6f5ce82b8e9b66f3bc722d247b37ce93e':raise ValueError('unsupported PuzzleJAX commit')
 if v['game'] not in {'Zen_Puzzle_Garden', 'Multi-word_Dictionary_Game', 'Take_Heart_Lass', 'atlas shrank', 'limerick', 'sokoban_match3', 'sokoban_basic', 'notsnake'} or v['env_id']!=v['game']:raise ValueError('unsupported PuzzleJAX game')
 if type(v['level_index']) is not int or v['level_index']!=0:raise ValueError('invalid level index')
 if v['max_steps']!=100 or type(v['max_steps']) is not int:raise ValueError('official LLM loop budget is 100 actions')
 validate_engine_versions(v['engine_versions'], {'jax': '0.7.1', 'jaxlib': '0.7.1', 'flax': '0.11.2', 'chex': '0.1.90', 'gymnax': '0.0.9', 'hydra-core': '1.3.2', 'lark': '1.2.2', 'einops': '0.8.1', 'Pillow': '11.3.0', 'numpy': '2.2.6', 'orbax-checkpoint': '0.11.25', 'optax': '0.2.5', 'etils': '1.13.0'})
 if v['family']!=v['game']:raise ValueError('unsupported native family binding')
 if type(v['seed'])is not int or not 0<=v['seed']<2**32:raise ValueError('unsupported JAX PRNG seed')
 if v['capabilities']!={'images':False,'action_mode':'enum','timing':'action-stepped','native_truncation':False}:raise ValueError('unsupported ASCII observation/action profile')
