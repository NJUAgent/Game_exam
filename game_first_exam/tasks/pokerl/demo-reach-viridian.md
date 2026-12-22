# Demo — PokeRL-ReachViridian

Exam folder: `pokerl-reach-viridian-i01-standard` (benchmark `PokeRL`).

- **Task**: Starting from the frozen Pallet Town save after obtaining a starter and winning the first rival battle, travel north through Route 1 and reach Viridian City before the 1500-step budget is exhausted. Handle any wild Pokemon encounters along the route without losing the whole party.
- **Controls**: You start in Pallet Town outside Professor Oak's laboratory with your starter after the first rival battle. A route validator reads game memory for the map transitions from Pallet Town through Route 1 to Viridian City, the party's survival, and the final score.
- **Input → output**: PNG image → action enum
- **Budget**: native 1500; agent wall-clock 600 s; one episode, reset budget 0.
- **Scoring**: 100 if the route validator records Pallet Town (0), Route 1 (12), Viridian City (1) with at least one living party Pokemon at arrival within 1500 steps; else 0.

## Native example (upstream)

```python
from pokemon_env import PokemonRedEnv, PokemonRedWrapper

env = PokemonRedWrapper(PokemonRedEnv(rom_path="roms/sequence1_house_exit/PokemonRed.gb",
                                      headless=True, training_mode="house_exit"), stack_frames=4)
obs, info = env.reset()
print(obs.shape, info)            # (72, 80, 8), {'map_id': ..., 'player_x': ..., ...}
```

Exam-specific native parameters: `training_mode=None, rom_path="roms/sequence4_pallet_town/PokemonRed.gb"; single 1500-step Pallet Town -> Route 1 -> Viridian City route exam`.

## Required ROM and bundled save states

The native exam needs a legally obtained Pokemon Red Version (Game Boy, USA/EU, SGB Enhanced) ROM: `PokemonRed.gb`, 1,048,576 bytes, SHA-256 `5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b` (MD5 `3d45c1ee9abd5738df46d2bdda8b57dc`, SHA-1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`, CRC32 `9f7fdd53`). Place it at the path used by the task instance (`sequence1_house_exit/PokemonRed.gb` for house-exit, story-run and starter-sweep; `sequence3_battle/PokemonRed.gb` for rival-battle; `sequence4_pallet_town/PokemonRed.gb` for reach-viridian); copying it into all sequence directories also works. The PyBoy 2.6.1 `.gb.state` save states for the sequences used by each task are already bundled in that task's `environment/sim/roms/` (generated locally from the supplied legally obtained ROM and verified with upstream memory_reader.py). The adapter verifies ROM size/SHA-256 and save-state presence and fails closed. Public PWhiddy/PokemonRedExperiments states belong to a different setup and must not be substituted without verifying ROM/PyBoy compatibility, task alignment and license. The repository never ships or downloads the ROM.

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

Instance fields (frozen): `{"env_id": "PokeRL-ReachViridian", "family": "reach-viridian", "frame_stack": 4, "native_max_steps": 1500, "observation_profile": "image-v1", "per_run_steps": 1500, "rom_path": "/srv/pokerl/roms/sequence4_pallet_town/PokemonRed.gb", "runs": 1, "training_mode": null}`

## Demo status

Recorded with the repo adapter on the pinned PokeRL checkout (reddheeraj/PokemonRL@7a6710d) and PyBoy 2.6.1 in a local Linux container, using the frozen calibration controller: **294 actions**, success=1, starter=Charmander, story_complete=False, rival_battle_won=False, runs=1/1, starters_mask=2 (run took 2.13 s). The audit frames are the live native Pokemon Red game screen (72x80 grayscale, frame-stacked in the native wrapper), not synthetic.

First recorded frame: step 1, action `left`, map=0, pos=(11,12), party=1, in_battle=False.

Last recorded frame: step 294, action `up`, map=1, pos=(21,35), party=1, in_battle=False, success=1.


![recorded demo](demo-reach-viridian.png)

The PNG above is a contact sheet of live native Pokemon Red Game Boy frames captured by the adapter frame(); not synthetic.
