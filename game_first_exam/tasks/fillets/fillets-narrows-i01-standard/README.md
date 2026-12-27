# fillets-narrows-i01-standard

| | |
|---|---|
| Benchmark | Fish Fillets NG · Authored rooms |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Fish Fillets NG has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `fillets` / `game-agent` |
| Family / instance | `narrows` / seed 42 |
| Oracle | `full` |
| Agent time budget | 55 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Escort both fish through a succession of tight shafts and falling obstacles.

## Difficulty
The decision budget is 124.

## Reference solution
The oracle replays a route through the public client.

## Verification
Get the small and big fish safely out through an open boundary. Each fish out of the room in the final state earns 0.5. The game ends when both have escaped or a fish dies. Escaped fish still count after a death or a budget limit. There is no reset.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
