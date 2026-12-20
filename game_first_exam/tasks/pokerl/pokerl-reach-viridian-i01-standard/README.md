# pokerl-reach-viridian-i01-standard

| | |
|---|---|
| Benchmark | PokeRL |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PokeRL has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pokerl` / `game-agent` |
| Family / instance | `reach-viridian` / seed 0 |
| Oracle | `none` — No solution file shipped (oracle = none). Frozen local calibration controller reaches Viridian City from Pallet Town through Route 1 in 294 steps on the pinned PyBoy 2.6.1 ROM/save-state; the legal ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Starting from the frozen Pallet Town save after obtaining a starter and winning the first rival battle, travel north through Route 1 and reach Viridian City before the 1500-step budget is exhausted. Any wild Pokemon encounters along the route must be handled without losing the whole party.

## Difficulty
Standard PokeRL route exam: overworld navigation from Pallet Town through Route 1 to Viridian City, with wild Pokemon encounters and a 1500-step budget.

## Reference solution
No solution file is shipped (`oracle = none`). In local validation the frozen calibration controller reaches Viridian City from Pallet Town through Route 1 at step 294. The frozen `initial_state_sha256` is `7f46bc2bf32008bbb56f702f2b8825b180feb989fb84832bc965d1248bdee3b0`. The legally supplied ROM is not redistributed; the generated PyBoy 2.6.1 save states are bundled in the task build context.

## Verification
The route validator requires the start map Pallet Town (0), Route 1 (12) visited, Viridian City (1) reached with at least one party Pokemon alive at arrival, and an objective ending within 1500 steps; success is not taken from the native terminated flag alone. The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded validator conditions hold, `native_steps` equals the accepted step count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native game image; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
