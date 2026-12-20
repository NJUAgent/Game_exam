# lllooot-escape-i01-standard

| | |
|---|---|
| Benchmark | LLLOOOT! |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: LLLOOOT! has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `lllooot` / `game-agent` |
| Family / instance | `escape` / seed 42 |
| Oracle | `full` |
| Agent time budget | 180 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Escape mansion 3 after collecting all loot and mapping every room. Avoid being spotted. Earn 0.25 × loot / total even on an unfinished run. A successful exit adds 0.60 plus 0.15 / (1 + spotted). A clean exit scores 1, an exit after one spotting scores 0.925. Being spotted does not end play.

## Difficulty
The decision budget is 150.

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
