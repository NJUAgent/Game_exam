# blackbox-variable-i02-standard

| | |
|---|---|
| Benchmark | Black Box |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Black Box has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `blackbox` / `game-agent` |
| Family / instance | `variable` / seed 79655381 |
| Oracle | `full` |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Native `w20h20m13M22` board frozen with seed 79655381. The reference solution takes 20 actions.

## Difficulty
Infer both the positions and count of 13–22 hidden balls from 80 edge ports.

## Reference solution
The oracle places the reference marks and checks the board through the native client in 20 actions.

## Verification
The isolated verifier checks the frozen start and native outcome. See the [benchmark README](../README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
