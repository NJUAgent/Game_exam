# conquest-championship-i01-standard

| | |
|---|---|
| Benchmark | Conquest |
| Mode | standard (`conquest-bot/2.0`) |
| Twin | — (none: Conquest has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `conquest` / `game-agent` |
| Family / instance | `championship` / seed 426587 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Freeze one bot for a two-agent match. Each official seed is played in both seats.

## Difficulty
Plan expansion and defend continents across starting positions.

## Reference solution
The oracle uses the low-ID strategy and practices against its saved version.

## Verification
Harbor records submission presence. The separate two-bot match reports wins and stores replays.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
