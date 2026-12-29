# blackbox-compact-i01-standard

| | |
|---|---|
| Benchmark | Black Box |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this puzzle uses the standard client, PROTOCOL §2) |
| Simulator / robot | `blackbox` / `game-agent` |
| Family / instance | `compact` / seed 92381604 |
| Oracle | `full` |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Find the concealed balls by firing beams through the box, then mark and check a consistent placement. This instance uses a 5×5 board and a 64-action budget.

## Difficulty
The 5×5 board contains three balls. Beam readings constrain the possible layouts.

## Reference solution
The oracle applies 4 ordinary native moves and reaches native completion.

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
