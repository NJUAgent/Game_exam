# nmmo-minigames-king-of-the-hill-i01-standard

| | |
|---|---|
| Benchmark | Neural MMO Minigames |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Neural MMO Minigames has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `nmmo_minigames` / `game-agent` |
| Family / instance | `king-of-the-hill` / seed 44 |
| Oracle | `partial` — Waiting-policy baseline; not a goal-success proof. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10.19-slim-bookworm@sha256:23f63358922e79a794f71be8f3723c84e5ccca9638af3f74456dc73d6184499e` |

## Task
Frozen seed 44; native 2.1.2 king-of-the-hill. See ../README.md for rules, deviations and verification.

## Difficulty
Describe this game's task-specific difficulty in its README.

## Reference solution
See `solution/`.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 4 GiB |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 4 GiB |

- GPU: not needed.
