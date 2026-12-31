# nmmo-exploration-i02-standard

| | |
|---|---|
| Benchmark | Neural MMO 2.0 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: player-local observations and live native population) |
| Simulator / robot | `nmmo` / `game-agent` |
| Family / instance | `exploration` / seed 45 |
| Oracle | `partial` — Frozen upstream Melee trajectory reaches native death with nonzero task_score; partial baseline, not a goal-success proof. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10.19-slim-bookworm@sha256:23f63358922e79a794f71be8f3723c84e5ccca9638af3f74456dc73d6184499e` |

## Task
Reach a Chebyshev distance of 16 tiles from your spawn position. The native DistanceTraveled task measures displacement, not path length. Your score is its maximum progress during the episode, from 0 to 1. Completing the goal does not stop the world; death or tick 128 ends the episode.

## Difficulty
Manage local information, resources and combat while all native actors advance together.

## Reference solution
Frozen upstream Melee controller trajectory: 24 ticks, score 0.5625,
success 0. This is a partial baseline, not a proven optimal policy. Actions are oracle-only.

## Verification
Separate network-disabled verifier validates sealed native reward, task progress, death/horizon and instance binding.
See the parent benchmark README for source, deviations, isolation and validation limits.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 4 GiB |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 4 GiB |

- GPU: not needed.
