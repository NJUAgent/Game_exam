# PokeRL-StarterSweep

Complete three consecutive opening stories in Pokemon Red. Each run starts in the same upstairs bedroom. Leave home, visit Oak's lab, choose a starter and win your first rival battle with the starter alive. Use Bulbasaur, Charmander and Squirtle once each, in any order.

## Native example

```python
from pokemon_env import PokemonRedEnv, PokemonRedWrapper

env = PokemonRedWrapper(PokemonRedEnv(rom_path='/srv/pokerl/roms/sequence1_house_exit/PokemonRed.gb',
                                      headless=True, training_mode=None), stack_frames=4)
obs, info = env.reset()
print(obs.shape)  # (72, 80, 8)
env.close()
```

## Current exam

See [the benchmark README](README.md) for local ROM preparation, the simulator pin and the new native replay. See [the task instructions](pokerl-starter-sweep-i04-standard/instruction.md) for the public client and scoring. The frozen [instance](pokerl-starter-sweep-i04-standard/tests/instance.json) separates the native training limit from the exam budget.

## Historical illustration

The image below was captured under the earlier long-press configuration. It does not represent the current timing, score or run length.

![Earlier calibration](demo-starter-sweep.png)
