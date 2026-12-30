# PokeRL-RivalBattle

Win your first rival battle in Pokemon Red. You start in the battle in Oak's lab with Charmander. The battle must end with your first party member alive, without returning home after defeat.

## Native example

```python
from pokemon_env import PokemonRedEnv, PokemonRedWrapper

env = PokemonRedWrapper(PokemonRedEnv(rom_path='/srv/pokerl/roms/sequence3_battle/PokemonRed.gb',
                                      headless=True, training_mode='battle'), stack_frames=4)
obs, info = env.reset()
print(obs.shape)  # (72, 80, 8)
env.close()
```

## Current exam

See [the benchmark README](README.md) for local ROM preparation, the simulator pin and the new native replay. See [the task instructions](pokerl-rival-battle-i02-standard/instruction.md) for the public client and scoring. The frozen [instance](pokerl-rival-battle-i02-standard/tests/instance.json) separates the native training limit from the exam budget.

## Historical illustration

The image below was captured under the earlier long-press configuration. It does not represent the current timing, score or run length.

![Earlier calibration](demo-rival-battle.png)
