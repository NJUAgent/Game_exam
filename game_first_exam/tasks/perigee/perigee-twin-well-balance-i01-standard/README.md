# perigee-twin-well-balance-i01-standard

| | |
|---|---|
| Benchmark | Perigee |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Perigee has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `perigee` / `game-agent` |
| Family / instance | `twin-well-balance` / seed 0 |
| Oracle | `full` |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.23.2-bookworm-slim@sha256:43aeff40f4afc22e83f7589a2f37e111cff5ca84529571f1c8415bcc5fcc21b2` |

## Task
Launch the probe through the target on the original Twin Well Balance layout in one shot.

## Difficulty
Two offset gravity wells bend the flight. Preview coordinates are rounded to a 6-unit grid. Maximum launch speed is 116.4 world units per second.

## Reference solution
See `solution/`.

## Verification
The isolated verifier checks the single flight's outcome and proximity score. See the [benchmark README](../../../benchmarks/perigee/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
