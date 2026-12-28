# tetris-lines-10-i01-standard

| | |
|---|---|
| Benchmark | Tetris |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Tetris has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `tetris` / `game-agent` |
| Family / instance | `tetris-classic` / seed 6173 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Clear 10 lines in native Tetris.

## Difficulty
A fixed native 10 by 20 board with gravity, a four-piece preview and one held piece. The line target varies by Task; the shared cap is 1000 actions. Difficulty has not been calibrated with model runs.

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
