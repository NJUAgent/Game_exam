# Demo — PokeRL-HouseExit

Exam folder: `pokerl-house-exit-i01-standard` (benchmark `PokeRL`).

- **Task**: Leave the protagonist's house: navigate from the bedroom to the front door and step outside. The native house-exit episode ends when the map changes from the house interior to the outside.
- **Controls**: You start in the protagonist's bedroom at the frozen house-exit save state.
- **Input → output**: PNG image → action enum
- **Budget**: native 200; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the protagonist leaves the house (the native house-exit episode ends with the map outside); else 0.

## Native example (upstream)

```python
from pokemon_env import PokemonRedEnv, PokemonRedWrapper

env = PokemonRedWrapper(PokemonRedEnv(rom_path="roms/sequence1_house_exit/PokemonRed.gb",
                                      headless=True, training_mode="house_exit"), stack_frames=4)
obs, info = env.reset()
print(obs.shape, info)            # (72, 80, 8), {'map_id': ..., 'player_x': ..., ...}
```

Exam-specific native parameters: `training_mode="house_exit", rom_path="roms/sequence1_house_exit/PokemonRed.gb"`.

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

Instance fields (frozen): `{"env_id": "PokeRL-HouseExit", "family": "house-exit", "frame_stack": 4, "native_max_steps": 200, "observation_profile": "image-v1", "rom_path": "/srv/pokerl/roms/sequence1_house_exit/PokemonRed.gb", "training_mode": "house_exit"}`

## Demo status

The native runtime for this exam is not calibrated on this development host (Requires a legally obtained Pokemon Red ROM and the sequence save state (not shipped): the Python dependencies and the pokemon_env import were verified in a Linux container, the ROM is the remaining blocker for a live recording.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO. A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is generated locally into `output/pokerl-replays/` by the scratch demo simulator; the committed contact sheet is `demo-house-exit-synthetic.png`.

![synthetic demo](demo-house-exit-synthetic.png)
