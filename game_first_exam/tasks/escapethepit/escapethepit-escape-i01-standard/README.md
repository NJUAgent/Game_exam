# escapethepit-escape-i01-standard

| | |
|---|---|
| Benchmark | Escape the Pit |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Escape the Pit has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `escapethepit` / `game-agent` |
| Family / instance | `escape` / seed 42 |
| Oracle | `full` |
| Agent time budget | 45 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Escape all nine floors in 87 actions. Each new floor cleared earns 1/9. Score equals (9 − lowest depth reached) / 9. Captures preserve credit and clearing a floor again adds nothing.

## Difficulty
The decision budget is 87.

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
