# procgen-heist-i02-standard

| | |
|---|---|
| Benchmark | Procgen |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Procgen has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `procgen` / `game-agent` |
| Family / instance | `procgen-heist` / seed 102 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10.18-slim-bookworm@sha256:445b9efb2c047a7ccdb30d293fd6b1aa0f62a55062dc2b69051df91e10848749` |

## Task
Collect the gem. Keys unlock doors of the same color. Use the visible maze and update your plan as you collect keys.

## Difficulty
The native level rewards the mechanics described in the instruction.

## Reference solution
The authoring replay reaches native completion in 76 steps. The trusted simulator and independent verifier grade the replay.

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
