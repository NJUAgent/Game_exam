# holding-pattern-mixed-traffic-i01-standard

| | |
|---|---|
| Benchmark | Holding Pattern |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Holding Pattern has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `holding-pattern` / `game-agent` |
| Family / instance | `mixed-traffic` / seed 2 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.23.2-bookworm-slim@sha256:43aeff40f4afc22e83f7589a2f37e111cff5ca84529571f1c8415bcc5fcc21b2` |

## Task
Native Holding Pattern assignment `a2`: 5 arrivals, 8 departures.
Single sealed controller submission, 600 s authoring budget and 10 s
execution budget. See the [benchmark README](../../../benchmarks/holding-pattern/README.md)
for the penalty target, reference evaluation, isolation and replay.

## Difficulty
Interleave takeoffs and landings without sacrificing separation or fuel efficiency.

## Reference solution
See `solution/`.

## Verification
The offline verifier checks flight counts, native penalty components, completion and the collision factor.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
