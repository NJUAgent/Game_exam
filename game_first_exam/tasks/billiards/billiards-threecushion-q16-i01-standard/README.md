# billiards-threecushion-q16-i01-standard

| | |
|---|---|
| Benchmark | Billiards |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Billiards has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `billiards` / `game-agent` |
| Family / instance | `threecushion` / seed 0 |
| Oracle | `partial` — Upstream reference shot earns partial points under the pinned engine. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.23.4-bookworm-slim@sha256:5ec23b7c622b00547753bc6ffd78085dd868a68aeb41c8e0a1418f033e13d96d` |

## Task
Upstream exam threecushion, question 16, under fixed-step native physics.

## Difficulty
Pending calibration. This task measures a single continuous-control shot.

## Reference solution
The pinned upstream reference stroke scores 1/3 points with this backend.

## Verification
The independent grader recomputes the exam score from trusted native shot events and stationary positions.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
