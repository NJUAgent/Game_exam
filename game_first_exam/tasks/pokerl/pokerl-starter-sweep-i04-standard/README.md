# pokerl-starter-sweep-i04-standard

| | |
|---|---|
| Benchmark | PokeRL |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PokeRL has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pokerl` / `game-agent` |
| Family / instance | `starter-sweep` / seed 3 |
| Oracle | `none` — No solution file shipped (oracle = none). Frozen local calibration controller completes the three-run sweep (Bulbasaur 775 + Charmander 491 + Squirtle 501 = 1767 steps) on the pinned PyBoy 2.6.1 ROM/save-state; the legal ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context. |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
This episode runs three consecutive story runs from the same bedroom save, each with a 3000-step budget. In every run obtain a starter, leave the house, visit Oak's lab and win the first rival battle; across the three runs use each of Bulbasaur, Charmander and Squirtle exactly once.

## Difficulty
Expert PokeRL exam: three consecutive full-story runs from the same save with different starter configurations, one program for all runs, 3000 steps per run.

## Reference solution
No solution file is shipped (`oracle = none`). In local validation the frozen calibration controller completes three consecutive runs with bulbasaur, charmander and squirtle (775 + 491 + 501 actions; 1767 total). The frozen `initial_state_sha256` is `ad0d7902ba15d0306be165a88965faeb778ec1d883f6ab271d6c7ecb4d3c0b87`. The legally supplied ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context.

## Verification
The exam runs 3 consecutive story runs from the same save (3000 steps each); the episode succeeds only when all runs complete the story and the three runs use three distinct starters (verified from game memory). The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded validator conditions hold (`story_complete` and starter/story flags for the Hard exam; all runs complete with the full starter mask for the Expert exam), `native_steps` equals the accepted step count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native game image; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
