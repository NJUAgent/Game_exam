# sails-convoy-i01-standard

| | |
|---|---|
| Benchmark | Sails |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Sails has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sails` / `game-agent` |
| Family / instance | `convoy` / seed 42 |
| Oracle | `full` |
| Agent time budget | 50 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Portfolio challenge. Survey all 9 ports and return to 0. During trade visit at least 8 ports. Finish at port 1 with at least 6650 cash and an empty hold. The 5 highest commodity profits, largest first, must respectively reach at least [1700, 1050, 760, 475, 285]. Across all qualifying commodities, deliver at least 95 net units. Require at least 6 supplier ports, 4 customer ports and 7 distinct ports in their union.

## Difficulty
The decision budget is 35.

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
