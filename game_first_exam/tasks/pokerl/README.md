# PokeRL

Source: `https://github.com/reddheeraj/PokemonRL` at commit `7a6710d2cc1214e6cd606a9fc984ce789de32d2e` (Pokemon Red on PyBoy; upstream environment pinned inside the sim image).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Leave the protagonist's house from the bedroom save | 72×80 game PNG / 7 native button actions | reach the outside map 100; else 0 | 200 steps, 600 s | once | fixed bedroom save | independent verifier: outside map + objective termination; no native-terminated-only pass |
| Medium | Win the first rival battle from the battle save | same | battle won with first party Pokemon alive 100; else 0 | 500 steps, 600 s | once | fixed rival-battle save | independent verifier: rival battle seen and won, positive post-battle HP and objective termination |
| Hard | From the bedroom, complete the opening story, obtain a starter and beat the rival | same | starter + outside + lab + rival win 100; else 0 | 3000 steps, 600 s | once | continuous story, no save switching | independent verifier: story flags from game memory |
| Expert | Complete the story in three consecutive runs from the bedroom save, using Bulbasaur, Charmander and Squirtle once each | same | all three runs complete + starter mask 7 100; else 0 | 3000 steps per run, shared 1800 s total | one episode | different starters, one frozen program, image-only observation | independent verifier: run counters + starter mask 7 + story flags |
| Reach | From Pallet Town after the first rival battle, cross Route 1 handling wild encounters and reach Viridian City | same | reach Viridian City with a living party 100; else 0 | 1500 steps, 600 s | once | fixed post-rival Pallet Town save; battles, running and items allowed; Standard mode | independent verifier: map transitions (Pallet Town 0 → Route 1 12 → Viridian City 1) + party alive + action steps and final score |

## Native settings
- Engine: `PokemonRedEnv` + `PokemonRedWrapper` from the pinned PokeRL checkout on PyBoy 2.6.1; `gymnasium==1.1.1`, `numpy==1.26.4`, `Pillow==11.1.0`, `opencv-python-headless==4.11.0.86`, `imageio==2.37.0`, `imageio-ffmpeg==0.6.0`. The game screen is the only observation (72x80 grayscale, 4-frame stacked inside the native wrapper).
- Actions: the 7 native button actions (`noop`, `up`, `down`, `left`, `right`, `a`, `b`); one action = one native step (the env applies its own frame skip).
- All five tasks use `coding`. Programs consume one 80 by 72 grayscale PNG and issue one enum action via GameClient. There is no game window, automatic model image delivery or direct VLM binding.
- The frozen policy is a replay of public button names. It can use only the public step count and done flag. It never receives RAM or a run counter. Under the default restricted Harbor 0.31.0 configuration the Oracle reaches only `sim`. The simulator has no external route, the monitor waits for health, and the separate verifier is offline.
- Programs receive only the most recent grayscale screen. The wrapper internally stacks four (screen, exploration-mask) pairs. The screen-only exam intentionally withholds the exploration masks and older images. The video duplicates the grayscale channel into RGB.
- This is a sequence of custom objectives, not the original RL training task. The exam score is 100 or 0 per task. The suite takes the unweighted mean across the five families (`family_macro`), preserving ties. The summed training reward is reported separately and never breaks ties.

### Native comparison

`game_first_exam/tests/native_pokerl.py` runs in the pinned simulation dependencies with a local cartridge path as its sole argument. It checks the initial state, then compares the adapter with an independent upstream wrapper at every accepted input. The stock wrapper uses two one-tick directional taps or one A/B tap, then skips four ticks. The existing exam profile holds a button for six ticks, releases for 21, then runs the same four-tick skip. No-op costs four ticks. Both use the native PyBoy physics and upstream reward function. These profiles are **not interchangeable**. Stock and held first-step images differed on four of five exams, and rewards differed on three. For example, the opening right action in House Exit returned 0 with stock timing and 3 with exam timing. Do not report the exam as a stock-timing RL score.

At matching exam timing, the independent replay matched the complete stacked observation, screen, info and reward on every action. Upstream termination agreed on House Exit. Rival Battle, Reach Viridian and the story runs require exam-specific endings. Rival victory requires a witnessed trainer battle ending with positive HP outside the house. The story also requires a recognized starter, an outside visit and a lab visit. The sweep resets from the bedroom following each run, including step exhaustion, requires all three victories, and checks the three-species bit mask. The route requires Pallet Town, Route 1 and arrival in Viridian City with a living party. A blackout ends the route in failure. Each task has a separate exam step limit. The sweep uses one shared 1800 s session.

## Required ROM and bundled save states

Use a legally obtained English USA/EU SGB Enhanced cartridge dump (1,048,576 bytes, SHA-256 `5ca7ba01642a3b27b0cc0b5349b52792795b62d3ed977e98a09390659af96b7b`). On a Docker host with a containerd image store, run

```bash
python scripts/prepare_pokerl_rom.py /path/to/PokemonRed.gb
```

This checks the dump and loads a reproducible, digest-pinned local OCI layer. No network is needed for this command. Keep ROMs outside the repository and do not publish the layer or derived sim images. The Dockerfiles copy the ROM only into the simulation at the path pinned by each instance. The verifier and main containers receive no ROM. The tracked PyBoy save states use sequence1 for the bedroom, sequence3 for the rival battle and sequence4 for the route.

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
- All five tasks ship deterministic button replays under `solution/` (`oracle = full`). The measurements above are calibration records.

## Demo

Per-exam interface demos (committed; one per exam):

- [PokeRL-HouseExit](demo-house-exit.md) — Exit the protagonist's house from the bedroom save state in Pokemon Red (PokeRL).
- [PokeRL-RivalBattle](demo-rival-battle.md) — Win the first rival battle from the frozen battle save state in Pokemon Red (PokeRL).
- [PokeRL-StoryRun](demo-story-run.md) — Complete the opening story from the bedroom save: obtain a starter, leave the house, visit the lab and beat the first rival (PokeRL).
- [PokeRL-StarterSweep](demo-starter-sweep.md) — Complete the opening story in three consecutive runs from the bedroom save, using each starter once (PokeRL).
- [PokeRL-ReachViridian](demo-reach-viridian.md) — Reach Viridian City from Pallet Town through Route 1 after the first rival battle in Pokemon Red (PokeRL).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters.
