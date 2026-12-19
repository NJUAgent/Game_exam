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

## Required legal assets (not redistributed)

The native exam needs a legally obtained Pokemon Red Version (Game Boy, USA/EU, SGB Enhanced) ROM: `PokemonRed.gb`, 1,048,576 bytes, SHA-256 `5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b` (MD5 `3d45c1ee9abd5738df46d2bdda8b57dc`, SHA-1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`, CRC32 `9f7fdd53`). Put it in each task sim build-context `environment/sim/roms/sequence1_house_exit/` and `environment/sim/roms/sequence3_battle/` together with PyBoy **2.6.1** save states named `PokemonRed.gb.state`. `sequence1_house_exit` must be the bedroom start after intro/name selection before obtaining a starter (used by house-exit, story-run and starter-sweep); `sequence3_battle` must be the in-battle first rival battle (battle_type==2, used by rival-battle); sequence2_exploration is not needed after the redesign. For this integration the two states were generated locally from the supplied legally obtained ROM with PyBoy 2.6.1 (scripted intro/gameplay) and kept only in ignored local build contexts; they are not redistributed. The adapter verifies ROM size/SHA-256 and save-state presence and fails closed. Public PWhiddy/PokemonRedExperiments states belong to a different setup and must not be substituted without verifying ROM/PyBoy compatibility, task alignment and license. The repository never ships or downloads the ROM.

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

Recorded with the repo adapter on the pinned PokeRL checkout (reddheeraj/PokemonRL@7a6710d) and PyBoy 2.6.1 in a local Linux container, using the frozen calibration controller: **151 actions**, success=1, starter=Charmander, story_complete=False, rival_battle_won=True, runs=1/1, starters_mask=2 (run took 2.17 s). The audit frames are the live native Pokemon Red game screen (72x80 grayscale, frame-stacked in the native wrapper), not synthetic.

First recorded frame: step 1, action `a`, map=40, pos=(5,6), party=1, in_battle=True.

Last recorded frame: step 151, action `a`, map=40, pos=(5,6), party=1, in_battle=False, success=1.


![recorded demo](demo-rival-battle.png)

The PNG above is a contact sheet of live native Pokemon Red Game Boy frames captured by the adapter frame(); not synthetic.
