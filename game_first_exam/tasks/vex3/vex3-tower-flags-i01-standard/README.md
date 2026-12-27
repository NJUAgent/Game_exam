# vex3-tower-flags-i01-standard

| | |
|---|---|
| Benchmark | Vex 3 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GameWorld Vex 3 has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `vex3` / `game-agent` |
| Family / instance | `tower-flags` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Activate both opening flags on the right in Act 6.

## Difficulty
Activate the flag on the starting floor (index 2) for 20 points, then activate the next flag on the right tower (index 3) for 80.

The game uses its native 30 Hz physics clock. The simulator waits for local assets to load before advancing the browser clock. After the character lands at spawn, play pauses between actions.

## Reference solution
Replay the recorded actions through the public GameClient. See `solution/`.

## Verification
Reach these milestones in order. Each pays once. The first death ends the run. Earned points are kept on death or an unfinished run.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
