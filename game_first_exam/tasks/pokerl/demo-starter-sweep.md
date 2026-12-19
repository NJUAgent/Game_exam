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

Instance fields (frozen): `{"env_id": "PokeRL-StarterSweep", "family": "starter-sweep", "frame_stack": 4, "native_max_steps": 9000, "observation_profile": "image-v1", "per_run_steps": 3000, "rom_path": "/srv/pokerl/roms/sequence1_house_exit/PokemonRed.gb", "runs": 3, "training_mode": null}`

## Demo status

Recorded with the repo adapter on the pinned PokeRL checkout (reddheeraj/PokemonRL@7a6710d) and PyBoy 2.6.1 in a local Linux container, using the frozen calibration controller: **1767 actions**, success=1, starter=Squirtle, story_complete=True, rival_battle_won=True, runs=3/3, starters_mask=7 (run took 7.62 s). The audit frames are the live native Pokemon Red game screen (72x80 grayscale, frame-stacked in the native wrapper), not synthetic.

First recorded frame: step 1, action `right`, map=38, pos=(4,6), party=0, in_battle=False.

Last recorded frame: step 1767, action `a`, map=40, pos=(5,6), party=1, in_battle=False, success=1.


![recorded demo](demo-starter-sweep.png)

The PNG above is a contact sheet of live native Pokemon Red Game Boy frames captured by the adapter frame(); not synthetic.
