# hotproperty-containment-i01-standard

| | |
|---|---|
| Benchmark | Hot Property |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Hot Property has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `hotproperty` / `game-agent` |
| Family / instance | `containment` / seed 45 |
| Oracle | `full` |
| Agent time budget | 180 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Save as much property as possible through level 3 on seed 45. Earn up to 50 points for property. Divide the value saved by the larger of €60 million and the sum of saved, lost and currently burning values, then multiply by 50. Earn up to 30 points in proportion to fires extinguished, reaching 30 at 18 fires. Add 10 points at level 2 and another 10 at level 3. Native failure forfeits only the level points. You must pour water and register at least one extinguished fire to earn credit.

## Difficulty
158 decisions with seed 45.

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
