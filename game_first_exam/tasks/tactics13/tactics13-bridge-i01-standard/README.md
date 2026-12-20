# tactics13-bridge-i01-standard

| | |
|---|---|
| Benchmark | 13s Tactics |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: 13s Tactics has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `tactics13` / `game-agent` |
| Family / instance | `bridge` / seed 42 |
| Oracle | `full` |
| Agent time budget | 113 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
On board 10, capture at least 2 of the 3 rival pieces and retain at least one ally.

## Difficulty
The decision budget is 33.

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
