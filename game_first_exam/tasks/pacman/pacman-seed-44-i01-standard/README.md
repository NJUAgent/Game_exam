# pacman-seed-44-i01-standard

| | |
|---|---|
| Benchmark | Pac-Man |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Pac-Man has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pacman` / `game-agent` |
| Family / instance | `seed-44` / seed 44 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Maximize the native Pac-Man score in one game with seed 44.

## Difficulty
Every full 200 native points earns 10 percentage points, capped at 100. For example, 590 gives 20, 1000 gives 50 and 2000 gives 100. The run ends at 2000, at native game over or after 240 actions. Your earned bands survive game over and unfinished play. The final suite score is the arithmetic mean across seeds.

## Reference solution
The oracle submits legal actions through GameClient on the live simulator.

## Verification
The isolated verifier checks the simulator metrics and recomputes the primary score.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
