# inklinetown-settlers-i01-standard

| | |
|---|---|
| Benchmark | Inkline Town |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Inkline Town has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `inklinetown` / `game-agent` |
| Family / instance | `settlers` / seed 42 |
| Oracle | `full` |
| Agent time budget | 360 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Govern island 42 for the entire 45-minute term. Average six annual scores. Each year awards up to 25 points for 50 residents, 20 for 15 fed homes, 15 for 35 approval, 20 for village rank and 20 for a cumulative number of completed crown deliveries equal to the year number. Each component scales proportionally from zero to its cap. Approval earns nothing in an empty town. A partial year counts in proportion to time elapsed while the town remains in play. A lost town keeps only completed years. Unplayed years contribute zero.

## Difficulty
270 decisions with seed 42.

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
