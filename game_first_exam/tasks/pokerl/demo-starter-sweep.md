# Demo — PokeRL-StarterSweep

Exam folder: `pokerl-starter-sweep-i04-standard` (benchmark `PokeRL`).

- **Task**: This episode runs three consecutive story runs from the same bedroom save, each with a 3000-step budget. In every run obtain a starter, leave the house, visit Oak's lab and win the first rival battle; across the three runs use each of Bulbasaur, Charmander and Squirtle exactly once.
- **Controls**: You start in the protagonist's bedroom. After each completed run the game resets to the same start save for the next run; the observation remains the game image only (no run counter), so your program must handle the three runs. The story validator reads the starter species and story flags from game memory for every run.
- **Input → output**: PNG image → action enum
- **Budget**: native 9000; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if all three runs complete the story (starter, outside, lab, rival battle won) and the three runs use three distinct starters (all of Bulbasaur, Charmander, Squirtle); else 0.

## Native example (upstream)

```python
from pokemon_env import PokemonRedEnv, PokemonRedWrapper

env = PokemonRedWrapper(PokemonRedEnv(rom_path="roms/sequence1_house_exit/PokemonRed.gb",
                                      headless=True, training_mode="house_exit"), stack_frames=4)
obs, info = env.reset()
print(obs.shape, info)            # (72, 80, 8), {'map_id': ..., 'player_x': ..., ...}
```

Exam-specific native parameters: `training_mode=None, rom_path="roms/sequence1_house_exit/PokemonRed.gb"; three consecutive runs from the same save with three distinct starters`.

## This repo client demo

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"])                  # action format / enum
print(spec["reset_budget"])                   # 0: no resets
obs = game.observe()                          # snapshot without spending a step
print(obs["step"], obs["done"])
if not obs["done"]:
    print(obs["observation"])                 # see the observation shape below
# obs = game.step(<an action from the action schema>, expected_step=obs["step"])
```

Expected observation shape (JSON skeleton, not a recorded frame):

```json
{
  "image_png_base64": "<PNG of the 72x80 Game Boy screen, RGB>",
  "image_height": 72,
  "image_width": 80
}
```

Instance fields (frozen): `{"env_id": "PokeRL-StarterSweep", "family": "starter-sweep", "frame_stack": 4, "native_max_steps": 9000, "observation_profile": "image-v1", "per_run_steps": 3000, "rom_path": "/srv/pokerl/roms/sequence1_house_exit/PokemonRed.gb", "runs": 3, "training_mode": null}`

## Demo status

The native runtime for this exam is not calibrated in this repository (Requires a legally obtained Pokemon Red ROM and the sequence save states (not shipped); the story/win validators read Pokemon Red memory and are code-complete but unvalidated without the ROM and frozen saves.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.

A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-starter-sweep-synthetic.png`.

![synthetic demo](demo-starter-sweep-synthetic.png)
