# tessel-hexagon-regions-i01-standard

| | |
|---|---|
| Benchmark | Tessel |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Tessel has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `tessel` / `game-agent` |
| Family / instance | `hexagon-regions` / seed 211 |
| Oracle | `full` |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8` |

## Task
Close same-color regions to earn native points.

## Difficulty
Six edges per tile create more placements, rotations and ways to leave a region open.

## Reference solution
See `solution/`.

## Verification
The isolated verifier reports the final native point total. See the [benchmark README](../../../benchmarks/tessel/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
