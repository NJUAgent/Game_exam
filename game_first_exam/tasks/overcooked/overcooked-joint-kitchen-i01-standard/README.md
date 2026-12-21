# overcooked-joint-kitchen-i01-standard

| | |
|---|---|
| Benchmark | Overcooked-AI |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Overcooked-AI has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `overcooked` / `chef` |
| Family / instance | `joint-kitchen` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Native Overcooked-AI 1.1.0, layout `cramped_room`, seed 42, horizon 200. Control mode is `joint`.
The Game Exam target is two deliveries. The isolated verifier checks delivery accounting and the frozen start.
The Oracle uses a reference trajectory from the native greedy planner.

## Difficulty
Coordinate both chefs in the cramped kitchen while food cooks.

## Reference solution
The native greedy planner delivers four soups in a 200-step replay. The Oracle reads the checked trajectory from `solution/`.

## Verification
The separate verifier uses the sealed simulator result and checks the benchmark metric against the frozen instance.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
