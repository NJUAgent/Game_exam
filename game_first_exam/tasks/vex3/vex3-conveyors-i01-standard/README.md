# vex3-conveyors-i01-standard

| | |
|---|---|
| Benchmark | Vex 3 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GameWorld Vex 3 has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `vex3` / `game-agent` |
| Family / instance | `conveyors` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Cross both speed belts in Act 4.

## Difficulty
Reach x ≥ 690 and y ≤ 271 on the upper belt for 15 points. Land on the lower belt (x from 695 to 795, y near 470) for 30. Return left along it on the ground to x ≤ 640 at the same height for 55. Coordinates are in world pixels with y increasing downward. “Near” means less than 1 pixel away. Grounded means a standing, running or sliding ground state with zero vertical velocity.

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
