# skatepark-coastline-i01-standard

| | |
|---|---|
| Benchmark | Golden Hour Skatepark |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Golden Hour Skatepark has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `skatepark` / `game-agent` |
| Family / instance | `coastline` / seed 42 |
| Oracle | `full` |
| Agent time budget | 95 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Free skate for up to 145 decisions. Aim for 450,000 banked points overall and 375,000 in your best settled combo.

See [instructions](instruction.md) for the score formula.

## Difficulty
145 decisions.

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
