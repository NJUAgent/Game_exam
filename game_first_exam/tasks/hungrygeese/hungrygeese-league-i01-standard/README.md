# hungrygeese-league-i01-standard

| | |
|---|---|
| Benchmark | Hungry Geese |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Hungry Geese has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `hungrygeese` / `game-agent` |
| Family / instance | `league` / seed 201 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Hungry Geese league. Maximize outright wins in 20 matches against four bot tiers. One episode has up to 3980 decisions. See [the frozen schedule](../README.md).

## Difficulty
The agent must maintain one controller across 20 independent openings using the public client.

## Reference solution
The solution runs through the public client and plays the entire schedule.

## Verification
The verifier recomputes the score from the trusted game service's match ledger.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
