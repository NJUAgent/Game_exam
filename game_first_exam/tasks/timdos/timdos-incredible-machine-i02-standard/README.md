# timdos-incredible-machine-i02-standard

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
Complete Puzzle 1. Move the lower blue bowling ball off its starting spot to the right of its conveyor, then get the basketball through the hoop. The native Puzzle 1 completion dialog satisfies both checkpoints. Keep it open for the observation. The observation is the native RGB canvas. The client accepts one keyboard or mouse action per step.

## Difficulty
Advanced tier, seed 0. There are 2 visual checkpoints. The primary score is the fraction reached.

## Reference solution
The client executes a fixed input sequence from the initial playable state. See `solution/actions.json`.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
