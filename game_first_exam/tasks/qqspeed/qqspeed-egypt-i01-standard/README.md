# qqspeed-egypt-i01-standard

| | |
|---|---|
| Benchmark | QQSpeed |
| Mode | standard (`qqspeed-program/1.0`) |
| Twin | — (none: QQSpeed has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `qqspeed` / `game-agent` |
| Family / instance | `egypt` / seed 2026 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Two laps, five native opponents, default skill, slot four. Run with the qqspeed suite. Oracle is a fixed calibration tape, never a model entry.

## Difficulty
Budget time across course reconstruction, handling tests and strategy search. Five opponents interact with the player and the first finisher starts a short grace period.

## Reference solution
See `solution/`.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 4 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 4 GiB | 256 | 4 GiB | — |
| verifier (as `main`) | 2 | 4 GiB | no cap | no GPU | 2 GiB |

- GPU: any NVIDIA GPU, held by `sim`.
- Recommended GPU: NVIDIA RTX 4090 with Vulkan graphics enabled.
