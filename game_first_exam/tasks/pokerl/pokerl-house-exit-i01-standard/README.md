# pokerl-house-exit-i01-standard

| | |
|---|---|
| Benchmark | PokeRL |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PokeRL has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pokerl` / `game-agent` |
| Family / instance | `house-exit` / seed 0 |
| Oracle | `none` — No solution file shipped (oracle = none). Frozen local calibration controller exits the bedroom/house and reaches the outside map in 50 steps on the pinned PyBoy 2.6.1 ROM/save-state; the legal ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Leave the protagonist's house: navigate from the bedroom to the front door and step outside. The native house-exit episode ends when the map changes from the house interior to the outside.

## Difficulty
Easy PokeRL exam: a short indoor navigation puzzle (stairs, NPC, front door) on the Game Boy screen with a 200-step budget.

## Reference solution
No solution file is shipped (`oracle = none`). In local validation the frozen calibration controller exits the bedroom and house and reaches the outside map at step 50. The frozen `initial_state_sha256` is `d548f52fc4ab03147a24ccbdcc84235a76e5c0c4f33e02577dc608e5f6527818`. The legally supplied ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded validator conditions hold (`story_complete` and starter/story flags for the Hard exam; all runs complete with the full starter mask for the Expert exam), `native_steps` equals the accepted step count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native game image; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
