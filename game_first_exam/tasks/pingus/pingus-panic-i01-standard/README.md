# pingus-panic-i01-standard

| | |
|---|---|
| Benchmark | Pingus |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Pingus has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pingus` / `game-agent` |
| Family / instance | `panic` / seed 42 |
| Oracle | `full` |
| Agent time budget | 185 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Save every penguin with a limited supply of turning and jumping skills.

## Difficulty
The decision budget is 74.

## Reference solution
The oracle replays a route through the public client.

## Verification
Reach the rescue quota on one Pingus map. Each penguin that reaches the exit adds 1/quota to your score, capped at 1. Partial rescues count at either budget limit. Your score starts at zero. There is no reset.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
