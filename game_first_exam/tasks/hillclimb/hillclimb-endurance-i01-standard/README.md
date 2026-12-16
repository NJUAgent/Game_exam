# hillclimb-endurance-i01-standard

| | |
|---|---|
| Benchmark | Hill Climb Racing Env |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Hill Climb Racing Env has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `hillclimb` / `game-agent` |
| Family / instance | `endurance` / seed 21 |
| Oracle | `full` |
| Agent time budget | 240 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Drive 500 metres along the course without crashing.

## Difficulty
The decision budget is 350.

## Reference solution
The oracle uses live pitch feedback through the public client.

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
