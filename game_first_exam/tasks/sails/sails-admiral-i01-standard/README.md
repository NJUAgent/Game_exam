# sails-admiral-i01-standard

| | |
|---|---|
| Benchmark | Sails |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Sails has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sails` / `game-agent` |
| Family / instance | `admiral` / seed 42 |
| Oracle | `full` |
| Agent time budget | 44 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Portfolio challenge. Survey all 9 ports and return to 0. During trade visit at least 9 ports. Finish at port 5 with at least 21800 cash and an empty hold. The 5 highest commodity profits, largest first, must respectively reach at least [9300, 7600, 1250, 210, 130]. Across all qualifying commodities, deliver at least 128 net units. Require at least 6 supplier ports, 4 customer ports and 9 distinct ports in their union.

## Difficulty
The decision budget is 45.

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
