# PokeRL-ReachViridian

Reach Viridian City in Pokemon Red. You start in Pallet Town outside Oak's lab after the first rival battle. Cross Route 1 and reach the city with at least one living party member. Battles, running from wild encounters and item use are allowed where available.

## Native example

```python
from pokemon_env import PokemonRedEnv, PokemonRedWrapper

env = PokemonRedWrapper(PokemonRedEnv(rom_path='/srv/pokerl/roms/sequence4_pallet_town/PokemonRed.gb',
                                      headless=True, training_mode=None), stack_frames=4)
obs, info = env.reset()
print(obs.shape)  # (72, 80, 8)
env.close()
```

## Current exam

See [the benchmark README](README.md) for local ROM preparation, the simulator pin and the new native replay. See [the task instructions](pokerl-reach-viridian-i01-standard/instruction.md) for the public client and scoring. The frozen [instance](pokerl-reach-viridian-i01-standard/tests/instance.json) separates the native training limit from the exam budget.

## Historical illustration

The image below was captured under the earlier long-press configuration. It does not represent the current timing, score or run length.

![Earlier calibration](demo-reach-viridian.png)
