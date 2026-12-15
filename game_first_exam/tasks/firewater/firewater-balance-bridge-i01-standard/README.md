# firewater-balance-bridge-i01-standard

| | |
|---|---|
| Benchmark | GameWorld Forest Temple |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GameWorld Forest Temple has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `firewater` / `game-agent` |
| Family / instance | `balance-bridge` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Complete Forest Temple level 14 with both characters.

## Difficulty
Time the jumps over the green pool, climb the air shaft and use the tilting bridge to reach the high ledge.

## Reference solution
Replay the recorded actions through the public GameClient. See `solution/`.

## Verification
Only the native level-completed event at the matching exits earns one point. Death or an unfinished level earns zero. Diamonds do not add points.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
