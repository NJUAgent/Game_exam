# flatland-arrival-pulse-i01-standard

| | |
|---|---|
| Benchmark | Flatland |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Flatland has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `flatland` / `game-agent` |
| Family / instance | `arrival-pulse` / seed 188 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Dispatch all 24 trains by tick 134 while meeting every public operating constraint.

## Difficulty
Maintain a chain of 23 exact arrival gaps across all 24 trains. Eight groups include simultaneous arrivals. Trains with the same arrival time must finish on the same tick, while intermediate stops and closures still apply. 72 station calls, 48 track closures and 23 arrival-gap constraints.

## Reference solution
The oracle uses the public client. The isolated verifier checks the result against native metrics.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
