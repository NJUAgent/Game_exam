# hive-planning-i01-standard

| | |
|---|---|
| Benchmark | Hive |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Hive has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `hive` / `game-agent` |
| Family / instance | `planning` / seed 11 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win against an opponent that searches through its next response.

## Difficulty
The opponent looks ahead 3 ply.

## Reference solution
The oracle replays a frozen 15-action win.

## Verification
The isolated verifier checks the native outcome. See the [Hive benchmark](../../../benchmarks/hive/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
