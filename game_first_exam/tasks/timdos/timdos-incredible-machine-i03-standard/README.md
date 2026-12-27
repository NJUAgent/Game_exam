# timdos-incredible-machine-i03-standard

| | |
|---|---|
| Benchmark | The Incredible Machine |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: The Incredible Machine has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `timdos` / `game-agent` |
| Family / instance | `puzzle` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Complete the first basketball puzzle and advance to Mirror Images in the same episode. Open the full workshop, deliver both blue balls to their separate baskets, then finish Puzzle 2.

## Difficulty
Expert tier, seed 0. All four checkpoints carry equal weight. The second workshop requires a mirrored mechanism. Both baskets must contain a ball at once. The final dialog can also confirm this condition when the game progresses quickly.

## Reference solution
The client plays the legal mouse and wait commands in `solution/actions.json`. It stops at the first full completion.

## Verification
The simulator checks the native RGB canvas. It distinguishes the puzzle numbers, the first brick floor, the paired enclosures, the two basket outlines and the balls inside them. The verifier checks the sealed progress and completion status.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
