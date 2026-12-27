# puzzlatoryexam-relay-i01-standard

| | |
|---|---|
| Benchmark | PUZZLATORY |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PUZZLATORY has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `puzzlatoryexam` / `game-agent` |
| Family / instance | `relay` / seed 42 |
| Oracle | `full` |
| Agent time budget | 55 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Room 16 — Visit the time inverter and trigger four or more gravity flips. Room 2 — Power the slot and enter the open exit. Room 6 — Open the exit using the time-inverted slot while you are reversed in time.

## Difficulty
The decision budget is 38.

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
