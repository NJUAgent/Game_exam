# procgen-plunder-i02-standard

| | |
|---|---|
| Benchmark | Procgen |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Procgen has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `procgen` / `game-agent` |
| Family / instance | `procgen-plunder` / seed 211 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10.18-slim-bookworm@sha256:445b9efb2c047a7ccdb30d293fd6b1aa0f62a55062dc2b69051df91e10848749` |

## Task
Hit enemy ships matching the target indicator and avoid friendly ships.

## Difficulty
Target matching while avoiding friendly ships. One frozen native hard level. DeepSeek difficulty has not been calibrated.

## Reference solution
A native gameplay replay exists. A completion replay is pending.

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
