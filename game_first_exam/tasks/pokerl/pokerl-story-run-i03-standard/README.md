# pokerl-story-run-i03-standard

| | |
|---|---|
| Benchmark | PokeRL |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PokeRL has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pokerl` / `game-agent` |
| Family / instance | `story-run` / seed 2 |
| Oracle | `none` — No solution file shipped (oracle = none). Frozen local calibration controller completes the opening story with Charmander in 491 steps on the pinned PyBoy 2.6.1 ROM/save-state; the legal ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
From the bedroom save, complete the opening storyline in one continuous run: obtain a starter Pokemon, leave the house, visit Oak's lab and win the first rival battle before the 3000-step budget is exhausted.

## Difficulty
Hard PokeRL exam: a multi-stage continuous storyline (indoor navigation, NPC dialogue, starter choice, laboratory sequence, overworld walk and a rival battle) with a 3000-step budget.

## Reference solution
No solution file is shipped (`oracle = none`). In local validation the frozen calibration controller completes the opening story with charmander at step 491. The frozen `initial_state_sha256` is `3b406c5d6d06affa0fbfdb2c44461a71da8aa454b50b538c42b7e9994a25dcef`. The legally supplied ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context.

## Verification
The story-progress validator requires the starter species, outside map, Oak's lab and a won rival battle from game memory within 3000 steps; success is not taken from the native terminated flag. The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded validator conditions hold (`story_complete` and starter/story flags for the Hard exam; all runs complete with the full starter mask for the Expert exam), `native_steps` equals the accepted step count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native game image; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
