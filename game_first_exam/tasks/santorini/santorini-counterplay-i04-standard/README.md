# santorini-counterplay-i04-standard

| | |
|---|---|
| Benchmark | Santorini |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Santorini has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `santorini` / `game-agent` |
| Family / instance | `counterplay` / seed 12 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win against a search opponent with a 13,000-node budget.

## Difficulty
The opponent uses iterative deepening up to 7 ply; the node budget can stop the search earlier.

## Reference solution
The oracle replays a frozen 12-action win.

## Verification
The isolated verifier checks the native outcome. See the [Santorini benchmark](../../../benchmarks/santorini/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
