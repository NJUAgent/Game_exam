# missioncontrol-pathfinder-i01-standard

| | |
|---|---|
| Benchmark | Mission Control |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Mission Control has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `missioncontrol` / `game-agent` |
| Family / instance | `pathfinder` / seed 0 |
| Oracle | `full` |
| Agent time budget | 95 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Confirm a Mars transfer with a final Earth periapsis of 170–240 km and at least 10,000 kg of current-stage fuel.

## Difficulty
You have 67 decisions.

## Reference solution
The reference replays 56 public commands.

## Verification
First Light scores 1 on mission_complete and 0 otherwise. On other flights an observed altitude of 100 km earns 0.1. A native mission_complete replaces this score with 0.3, 0.6 or 1 for matching zero, one or both final telemetry windows.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
