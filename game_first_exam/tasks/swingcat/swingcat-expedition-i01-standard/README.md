# swingcat-expedition-i01-standard

| | |
|---|---|
| Benchmark | Swing A Cat |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Swing A Cat has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `swingcat` / `game-agent` |
| Family / instance | `expedition` / seed 42 |
| Oracle | `full` |
| Agent time budget | 50 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Land grounded and unhooked with x in [43, 45] and y within 0.1 of 15.5. Accumulate at least 2 successful grapple(s) and 25 total attached frames. Raise reach to at least 6 by collecting three-leaf clovers. A single spike hit ends the attempt.

## Difficulty
The decision budget is 31.

## Reference solution
The oracle replays a route through the public client.

## Verification
The verifier checks the sealed episode and the game-specific metrics.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
