# driftline-crossover-i01-standard

| | |
|---|---|
| Benchmark | Driftline |
| Mode | standard (`driftline-program/1.1`) |
| Twin | — (none: Driftline has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `driftline` / `game-agent` |
| Family / instance | `crossover` / seed 0 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Develop a controller in 30 minutes of practice on Crossover. The last accepted submission drives one official lap from a fresh start. See [the task instructions](instruction.md) and [suite ranking](../README.md).

## Difficulty
The course crosses itself at different heights. The driver must distinguish the current road from the other branch and line up for the bends using the native chase camera and HUD.

## Reference solution
`solution/solve.sh` submits a fixed sequence recorded with the upstream test autopilot via the public client. Its expected finish is 53,290 ms after GO.

## Verification
The separate verifier checks the frozen instance and submission, gate order, trace, valid distance and final timing. A finish earns full progress and its elapsed time. A non-finish keeps the best valid fraction and counts 180,000 ms. Only a finish sets Harbor success.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 4 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | 1 GiB | — |
| verifier (as `main`) | 2 | 4 GiB | no cap | no GPU | 2 GiB |

- GPU: any NVIDIA GPU, held by `sim`.
- Recommended GPU: NVIDIA GeForce RTX 4090 with Vulkan graphics enabled.
