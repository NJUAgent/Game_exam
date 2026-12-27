# minihack-room-i01-privileged

| | |
|---|---|
| Benchmark | MiniHack |
| Mode | privileged |
| Twin | `minihack-room-i01-standard` |
| Simulator / robot | `minihack` / `game-agent` |
| Family / instance | `room` / seed 2117382936 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Reach the down staircase in the native 5x5 room. Seed 2117382936 and the native 100-action limit apply to each episode. The agent may inspect the local environment, reset and replay freely within the same wall-clock budget. These permissions also apply with restricted networking.

## Difficulty
Basic navigation.

## Reference solution
The offline reference uses 4 native actions and earns native return 1. It verifies reachability, not optimality or model ability; it is excluded from the agent image.

## Verification
The isolated verifier reads only the submitted `actions.json` for scoring. It rebuilds the frozen environment and replays the directions, checking native return, end status, action count and instance binding. Local `status()` and `replay()` are diagnostics. The fingerprint covers available native observations, seeds and counters. It cannot restore a NetHack checkpoint. The audit video comes from verifier replay.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
