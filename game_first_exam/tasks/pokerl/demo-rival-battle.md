# Demo — PokeRL-RivalBattle

Exam folder: `pokerl-rival-battle-i02-standard` (benchmark `PokeRL`).

- **Task**: Win the first rival battle against Blue. The episode ends when the battle ends; the win validator requires the first party Pokemon to be alive after the battle.
- **Controls**: You start at the frozen battle save state from the fixed starter configuration, just before the first rival battle.
- **Input → output**: PNG image → action enum
- **Budget**: native 500; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the battle ends with the first party Pokemon still alive (validated from the post-battle memory, not only the native terminated flag); else 0.

## Native example (upstream)

```python
from pokemon_env import PokemonRedEnv, PokemonRedWrapper

env = PokemonRedWrapper(PokemonRedEnv(rom_path="roms/sequence1_house_exit/PokemonRed.gb",
                                      headless=True, training_mode="house_exit"), stack_frames=4)
obs, info = env.reset()
print(obs.shape, info)            # (72, 80, 8), {'map_id': ..., 'player_x': ..., ...}
```

Exam-specific native parameters: `training_mode="battle", rom_path="roms/sequence3_battle/PokemonRed.gb"`.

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

Instance fields (frozen): `{"env_id": "PokeRL-RivalBattle", "family": "rival-battle", "frame_stack": 4, "native_max_steps": 500, "observation_profile": "image-v1", "per_run_steps": 500, "rom_path": "/srv/pokerl/roms/sequence3_battle/PokemonRed.gb", "runs": 1, "training_mode": "battle"}`

## Demo status

The native runtime for this exam is not calibrated yet (Requires a legally obtained Pokemon Red ROM and the sequence save state (not shipped): the Python dependencies and the pokemon_env import were verified in a Linux container, the ROM is the remaining blocker for a live recording.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO. A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-rival-battle-synthetic.png`.

![synthetic demo](demo-rival-battle-synthetic.png)
