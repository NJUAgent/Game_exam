# xx142-passage-i01-standard

| | |
|---|---|
| Benchmark | xx142-b2.exe |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: xx142-b2.exe has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `xx142` / `game-agent` |
| Family / instance | `passage` / seed 42 |
| Oracle | `full` |
| Agent time budget | 110 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Reach the exit of native level 3. Exit contact scores 1, otherwise 0.

## Difficulty
The decision budget is 1040.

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
