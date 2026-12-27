# hookwander-runway-i01-standard

| | |
|---|---|
| Benchmark | Wander |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Wander has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `hookwander` / `game-agent` |
| Family / instance | `runway` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Start at checkpoint 3. Activate the following crystals in order, 4 → 5 → 6 → 7. The game has already reached crystal 3 through normal play. You inherit the camera, momentum and hook charge at that point. The first command replaces the held keys. Earn one equal share for each of the 4 required contacts in order. Falling respawns the player. Earned shares are retained.

## Difficulty
Up to 240 decisions, with 1–60 physics ticks per input. The camera supplies the only observation.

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
