# PokeRL

Source: `https://github.com/reddheeraj/PokemonRL` at commit `7a6710d2cc1214e6cd606a9fc984ce789de32d2e` (Pokemon Red on PyBoy; unmodified).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Leave the protagonist's house from the bedroom save | game image / button actions | complete 100; fail 0 | 200 steps, 600 s | once | fixed save | [] |
| Medium | Win the first rival battle from the battle save | same | win 100; fail 0 | 500 steps, 600 s | once | fixed starter | [] |
| Hard | From the bedroom, complete the opening story, obtain a starter and beat the rival | same | all stages 100; else 0 | 3000 steps, 600 s | once | continuous story, no save switching; progress validator from game memory | [] |
| Expert | Complete the story in three consecutive runs from the bedroom save, using Bulbasaur, Charmander and Squirtle once each | same | all three runs 100; else 0 | 3000 steps and 600 s per run (3 runs, 1800 s total) | once per run | different starters, one frozen program, image-only observation | [] |

## Native settings
- Engine: `PokemonRedEnv` + `PokemonRedWrapper` from the pinned PokeRL checkout on PyBoy 2.6.1; the game screen is the only observation (PNG, 80x72, frame-stacked inside the native wrapper).
- Actions: the 7 native button actions (`noop`, `up`, `down`, `left`, `right`, `a`, `b`); one action = one native step (the env applies its own frame skip).
- ROM/save state: not redistributed; the evaluation host must supply a legally obtained Pokemon Red ROM and the frozen sequence save states at `/srv/pokerl/roms/` (`sequence1_house_exit`, `sequence3_battle`); without them `PokemonRedEnv.reset()` fails (environment fault, fail closed).
- Hard/Expert validators: a story-progress validator reads game memory through the native `PokemonRedMemory` API (`party_count`, first party species at 0xD16B for the starter species, map id at 0xD35E for the house/outside/lab maps, battle type at 0xD057 and first-party HP after the battle). Starter species use the documented Red/Blue internal indices (Bulbasaur 0x99, Charmander 0xB0, Squirtle 0xB5); maps: outside Pallet 0, Oak's lab 40, house 37/38. The Hard exam requires starter + outside visited + lab visited + won rival battle; the Expert exam requires all three runs complete with starter mask 7 (all three starters). Success is computed by the adapter/metric_rules from these flags, not from the native terminated flag alone.
- Multi-run exam: the adapter owns the run sequence inside one episode (the native env is reset to the same frozen start save for each run); the observation is image-only and has no run counter. Each run has its own 3000-step budget; the public `step` counts accepted steps across runs.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `pokerl-house-exit-i01-standard` | `house-exit` | `PokeRL-HouseExit` | 200 steps |
| `pokerl-rival-battle-i02-standard` | `rival-battle` | `PokeRL-RivalBattle` | 500 steps |
| `pokerl-story-run-i03-standard` | `story-run` | `PokeRL-StoryRun` | 3000 steps |
| `pokerl-starter-sweep-i04-standard` | `starter-sweep` | `PokeRL-StarterSweep` | 9000 steps |

## Interface audit / calibration TODO
- `initial_state_sha256` is a calibration placeholder; calibrate and validate the story-progress validator once a legally obtained ROM and the frozen save states are supplied (the pin fails closed on a different build).
- The memory addresses and starter/map constants used by the Hard/Expert validators come from the public Pokemon Red disassembly and the upstream `memory_reader.py`; they have not been executed against a real ROM in this repository.
- The Python requirements (pyboy==2.6.1, gymnasium==1.1.1, numpy, Pillow, opencv-python-headless) and the `pokemon_env` import were verified in a Linux container; the ROM/save state remains the blocker for live calibration and recordings.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [PokeRL-HouseExit](demo-house-exit.md) — Exit the protagonist's house from the bedroom save state in Pokemon Red (PokeRL).
- [PokeRL-RivalBattle](demo-rival-battle.md) — Win the first rival battle from the frozen battle save state in Pokemon Red (PokeRL).
- [PokeRL-StoryRun](demo-story-run.md) — Complete the opening story from the bedroom save: obtain a starter, leave the house, visit the lab and beat the first rival (PokeRL).
- [PokeRL-StarterSweep](demo-starter-sweep.md) — Complete the opening story in three consecutive runs from the bedroom save, using each starter once (PokeRL).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
