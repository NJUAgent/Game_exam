# game2048-2048-i01-standard

| | |
|---|---|
| Benchmark | 2048 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: 2048 has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `game2048` / `game-agent` |
| Family / instance | `2048-classic` / seed 5455 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Build a 2048 tile with native scoring.

## Difficulty
One fixed native 4 by 4 board with random tile spawning after legal moves. Reach a 2048 tile within 4096 accepted actions. Difficulty has not been calibrated with model runs.

## Reference solution
`solution/solve.sh` submits the stored `solution/actions.json` through the public GameClient. It has no direct simulator-state access.

## Verification
`tests/test.sh` invokes `/tests/grade.py`, installed by `tests/Dockerfile` from the pinned shared game-files image. The shared grader validates the collected native metrics, instance and episode record in a separate no-network container.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
