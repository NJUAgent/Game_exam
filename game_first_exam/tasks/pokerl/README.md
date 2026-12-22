# PokeRL

Source: `https://github.com/reddheeraj/PokemonRL` at commit `7a6710d2cc1214e6cd606a9fc984ce789de32d2e` (Pokemon Red on PyBoy; upstream environment pinned inside the sim image).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Leave the protagonist's house from the bedroom save | 72×80 game PNG / 7 native button actions | reach the outside map 100; else 0 | 200 steps, 600 s | once | fixed bedroom save | independent verifier: outside map + objective termination; no native-terminated-only pass |
| Medium | Win the first rival battle from the battle save | same | battle won with first party Pokemon alive 100; else 0 | 500 steps, 600 s | once | fixed rival-battle save | independent verifier: rival battle seen and won, positive post-battle HP and objective termination |
| Hard | From the bedroom, complete the opening story, obtain a starter and beat the rival | same | starter + outside + lab + rival win 100; else 0 | 3000 steps, 600 s | once | continuous story, no save switching | independent verifier: story flags from game memory |
| Expert | Complete the story in three consecutive runs from the bedroom save, using Bulbasaur, Charmander and Squirtle once each | same | all three runs complete + starter mask 7 100; else 0 | 3000 steps and 600 s per run (3 runs, 1800 s total) | once per run | different starters, one frozen program, image-only observation | independent verifier: run counters + starter mask 7 + story flags |
| Reach | From Pallet Town after the first rival battle, cross Route 1 handling wild encounters and reach Viridian City | same | reach Viridian City with a living party 100; else 0 | 1500 steps, 600 s | once | fixed post-rival Pallet Town save; battles, running and items allowed; Standard mode | independent verifier: map transitions (Pallet Town 0 → Route 1 12 → Viridian City 1) + party alive + action steps and final score |

## Native settings
- Engine: `PokemonRedEnv` + `PokemonRedWrapper` from the pinned PokeRL checkout on PyBoy 2.6.1; `gymnasium==1.1.1`, `numpy==1.26.4`, `Pillow==11.1.0`, `opencv-python-headless==4.11.0.86`, `imageio==2.37.0`, `imageio-ffmpeg==0.6.0`. The game screen is the only observation (72x80 grayscale, 4-frame stacked inside the native wrapper).
- Actions: the 7 native button actions (`noop`, `up`, `down`, `left`, `right`, `a`, `b`); one action = one native step (the env applies its own frame skip).
- Legal ROM/bundled save states: the ROM is not redistributed; the generated PyBoy 2.6.1 `.gb.state` save states are committed (tracked) in each task's `environment/sim/roms/` and copied to `/srv/pokerl/roms/` by the sim Dockerfile. Existing tasks bundle `sequence1_house_exit/` and `sequence3_battle/`; the reach-viridian task bundles `sequence4_pallet_town/`. Builders only need to place a legally obtained Pokemon Red (USA/EU, SGB Enhanced) ROM at the path named by the task instance (`sequence1_house_exit/PokemonRed.gb` for house-exit, story-run and starter-sweep; `sequence3_battle/PokemonRed.gb` for rival-battle; `sequence4_pallet_town/PokemonRed.gb` for reach-viridian); copying it into all sequence directories per task also works. The adapter verifies ROM size/SHA-256 and save-state presence and fails closed if either is missing or wrong.
- Files-only images and local builds: the adapter, requirements, instance schema and metric rules are pinned in `images/pokerl-files/FILES.json`. The repository's Harbor/prepare path (`harbor run --game-suite pokerl --standard ...` or `python scripts/prepare_games.py --suite pokerl --output ...`) assembles `connection-files`, `game-files` and `pokerl-files` locally from the pinned sources, so no GHCR push is required for local use (use a Docker containerd image store; see the repository README). Direct `docker build` of a task outside `prepare_games` needs those pinned files images present locally. Save states are bundled, so the builder only supplies the ROM.
- Adapter compatibility/deviations from the pinned upstream:
  1. **PyBoy 2.6.1 button timing**: the pinned upstream env uses one-frame button taps, which do not register movement with PyBoy 2.6.1. The adapter binds a longer native tap (`button_press`, 6 ticks, release, 21 ticks; the env adds its own 4-tick skip) to `_take_action`. The 7-action action set and reward/observation semantics are unchanged.
  2. **Native termination ordering**: upstream updates `previous_map_id`/`battle_started` inside reward computation before its termination check, so native `terminated` does not fire for map transitions or battle endings. The adapter records the objective events and seals the episode itself; the native reward is preserved. Metric rules verify objective termination and the task flags, not only native `terminated`.
  3. **Starter species**: corrected internal species mapping in the adapter to Bulbasaur `0x99`, Charmander `0xB0`, Squirtle `0xB1` (the earlier README had an incorrect Squirtle byte). The first party species is re-read until valid because party count can rise a few frames before the species byte is populated.
  4. **Easy objective**: `house-exit` success requires reaching the outside map (`map_id == 0`), not merely the first interior map change from the bedroom (38→37).

## Required ROM and bundled save states

- **ROM**: Pokemon Red Version, Game Boy, USA/EU (SGB Enhanced), English, `PokemonRed.gb`, 1,048,576 bytes, SHA-256 `5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b`, MD5 `3d45c1ee9abd5738df46d2bdda8b57dc`, SHA-1 `ea9bcae617fdf159b045185467ae58b2e4a48b9a`, CRC32 `9f7fdd53`. Derive it from your own legally owned cartridge (or an authorized copy); the repository never ships or downloads it.
  ```powershell
  # from the repository root: copy your legal ROM into every sequence directory of all five tasks
  $rom = "C:\path\to\PokemonRed.gb"
  Get-ChildItem game_first_exam/tasks/pokerl/pokerl-*-standard/environment/sim/roms/sequence* -Directory |
    ForEach-Object { Copy-Item $rom (Join-Path $_.FullName "PokemonRed.gb") }
  ```
- **Bundled save states**: PyBoy 2.6.1 save states (`<rom>.gb.state`) are committed in every task's `environment/sim/roms/`:
  - `sequence1_house_exit/PokemonRed.gb.state`: after intro/name selection in the protector's bedroom, map 38, position `(3, 6)`, party 0, not in battle (used by house-exit, story-run, starter-sweep).
  - `sequence3_battle/PokemonRed.gb.state`: in-battle first rival battle in Oak's lab, map 40, `battle_type == 2`, party 1 (Charmander `0xB0`) (used by rival-battle).
  - `sequence4_pallet_town/PokemonRed.gb.state`: Pallet Town outside Oak's lab after the starter and first rival battle, map 0, position `(12, 12)`, party 1 Charmander, not in battle (used by reach-viridian). `sequence2_exploration` is not needed.
- **State provenance**: all states were generated locally from the user-supplied legally obtained ROM with PyBoy 2.6.1 using scripted gameplay and verified with upstream `memory_reader.py`; they are bundled with each task so build hosts only provide the ROM. Do not substitute public PokeWhiddy/PokemonRedExperiments states without verifying ROM/PyBoy compatibility, task alignment and license.
- Validators: validators read game memory through the native `PokemonRedMemory` API (`party_count`, first party species at `0xD16B`, map id at `0xD35E`, battle type at `0xD057`, first-party HP). Starter species: Bulbasaur `0x99`, Charmander `0xB0`, Squirtle `0xB1`; maps: Pallet Town `0`, Viridian City `1`, Route 1 `12`, Oak's lab `40`, house `37/38`. Hard requires starter + outside visited + lab visited + won rival battle; Expert requires all three runs complete with starter mask 7. Reach-viridian requires start map 0, Route 1 visited, final map 1, at least one living party Pokemon, and the objective ending within 1500 steps.
- Multi-run exam: the adapter owns the run sequence inside one episode (resets to the same frozen bedroom save for each run); the observation is image-only and has no run counter. Each run has a 3000-step budget; public `step` counts accepted steps across runs.
- Route exam: reach-viridian owns a single 1500-step episode from the fixed post-rival Pallet Town save; it seals success when the map reaches Viridian City with a living party, and fails on timeout, blackout or a fainted party.
- Audit display: `adapter.frame()` returns the live native game image (72x80 RGB after grayscale duplication); the audit replay is recorded from these native frames and never decides the grade.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `pokerl-house-exit-i01-standard` | `house-exit` | `PokeRL-HouseExit` | 200 steps |
| `pokerl-rival-battle-i02-standard` | `rival-battle` | `PokeRL-RivalBattle` | 500 steps |
| `pokerl-story-run-i03-standard` | `story-run` | `PokeRL-StoryRun` | 3000 steps |
| `pokerl-starter-sweep-i04-standard` | `starter-sweep` | `PokeRL-StarterSweep` | 9000 steps (3 runs × 3000) |
| `pokerl-reach-viridian-i01-standard` | `reach-viridian` | `PokeRL-ReachViridian` | 1500 steps |

## Interface audit / calibration
- ROM SHA-256/size verified against the pinned profile. Frozen save states generated with PyBoy 2.6.1 and validated by reload: sequence1 (map 38, `(3,6)`, party 0, not battle), sequence3 (map 40, in battle, `battle_type 2`, party 1 Charmander), sequence4 (map 0, `(12,12)`, party 1 Charmander after the first rival battle).
- Frozen calibration controller (image-based battle menu controller; scripted opening macro) reaches the objectives at: house-exit **50** steps (outside map), rival-battle **151** steps (Charmander wins), story-run **491** steps, starter-sweep **1767** total steps (Bulbasaur 775, Charmander 491, Squirtle 501; all three starters won), reach-viridian **294** steps (Pallet Town → Route 1 → Viridian City, wild encounters handled, Charmander alive).
- Initial state pins (static fingerprint; changing engine/library/state/hash fails closed): house-exit `d548f52f...`, rival-battle `fe0801ce...`, story-run `3b406c5d...`, starter-sweep `ad0d7902...`, reach-viridian `7f46bc2b...` (full hashes in each `tests/instance.json`).
- The five runtime e2e runs (adapter + Game runtime + isolated verifier + replay recording) pass with success=1.0; committed demos are real recordings from the native game frames. `output/pokerl-replays/` contains the local untracked GIF/JSON/HTML/contact demo artifacts.
- The legal ROM is not committed; the generated save states are bundled. Everything else needed to build and run locally is in the repository: `prepare_games.py`/Harbor assembles the pinned files-only images locally (no registry push needed), and builders only place `PokemonRed.gb` in each task's `environment/sim/roms/` at the instance path. The adapter fails closed if the ROM or save state is missing.
- `oracle = none`: no solution file is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [PokeRL-HouseExit](demo-house-exit.md) — Exit the protagonist's house from the bedroom save state in Pokemon Red (PokeRL).
- [PokeRL-RivalBattle](demo-rival-battle.md) — Win the first rival battle from the frozen battle save state in Pokemon Red (PokeRL).
- [PokeRL-StoryRun](demo-story-run.md) — Complete the opening story from the bedroom save: obtain a starter, leave the house, visit the lab and beat the first rival (PokeRL).
- [PokeRL-StarterSweep](demo-starter-sweep.md) — Complete the opening story in three consecutive runs from the bedroom save, using each starter once (PokeRL).
- [PokeRL-ReachViridian](demo-reach-viridian.md) — Reach Viridian City from Pallet Town through Route 1 after the first rival battle in Pokemon Red (PokeRL).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym, YGOEnv, CREATE, Evolution Gym, Animal-AI and PokeRL; demo-only synthetic game-style displays for MK64 (its native runtime still needs the legally obtained game ROM; see the Calibration TODO).
