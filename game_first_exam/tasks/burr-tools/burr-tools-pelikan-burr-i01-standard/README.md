# burr-tools-pelikan-burr-i01-standard

| | |
|---|---|
| Benchmark | BurrTools |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: BurrTools has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `burr-tools` / `game-agent` |
| Family / instance | `pelikan-burr` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
7 pieces in the original Pelikan Burr assembly. See the [benchmark README](../../../benchmarks/burr-tools/README.md).

## Difficulty
The saved path takes 98 moves to reach the first split, despite having only seven pieces.

## Reference solution
See `solution/`.

## Verification
The isolated verifier uses the shared grader and the BurrTools separation metric.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
