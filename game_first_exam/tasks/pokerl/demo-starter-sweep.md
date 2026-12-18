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

The native exam needs a legally obtained Pokemon Red Version (Game Boy, USA/EU, SGB Enhanced) ROM: `PokemonRed.gb`, 1,048,576 bytes, SHA-256 `5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b` (MD5 `3d45c1ee9abd5738df46d2bdda8b57dc`, SHA-1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`, CRC32 `9f7fdd53`). Put it in each task sim build-context `environment/sim/roms/sequence1_house_exit/` and `environment/sim/roms/sequence3_battle/` together with PyBoy **2.6.1** save states named `PokemonRed.gb.state`. `sequence1_house_exit` must be the bedroom start after intro/name selection before obtaining a starter (used by house-exit, story-run and starter-sweep); `sequence3_battle` must be the in-battle first rival battle (battle_type==2, used by rival-battle); sequence2_exploration is not needed after the redesign. Generate states with the upstream `scripts/create_sequence_savestate.py 1` / `3` using PyBoy 2.6.1; it is an interactive SDL2 manual tool that writes `<rom>.gb.state` beside the ROM on Ctrl+C, so verify map/party/battle with upstream `memory_reader.py`. The adapter verifies ROM size/SHA-256 and save-state presence and fails closed. Public PWhiddy/PokemonRedExperiments states belong to a different setup and must not be substituted without verifying ROM/PyBoy compatibility, task alignment and license. The repository never ships or downloads the ROM.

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

The native runtime for this exam is not calibrated in this repository (Requires a legally obtained Pokemon Red (USA, Europe) (SGB Enhanced) ROM (SHA-256 5ca7ba01...) plus PyBoy 2.6.1 .gb.state files for sequence1_house_exit and sequence3_battle (not shipped); the sim build context roms/ directory must be populated by the evaluation host; the adapter verifies the ROM hash/size and save-state presence and fails closed.) so this demo documents the exact interface and the upstream/native example; a live recording can be produced once the deployment prerequisites are met. See the benchmark README's Calibration TODO.

A demo-only synthetic display (authored, watermarked SYNTHETIC DEMO, not the native game, not usable for calibration or scoring) is committed here as `demo-starter-sweep-synthetic.png`.

![synthetic demo](demo-starter-sweep-synthetic.png)
