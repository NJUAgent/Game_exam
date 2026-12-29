# elevator-saga-high-rise-i01-standard

| | |
|---|---|
| Benchmark | Elevator Saga |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Elevator Saga has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `elevator-saga` / `game-agent` |
| Family / instance | `high-rise` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Transport at least 110 passengers in 80 simulated seconds or less. The building has 21 floors and 5 elevators.

## Difficulty
Cover a tall 21-floor building with five elevators under a throughput deadline.

## Reference solution
The oracle replays a frozen 302-action native win.

## Verification
The isolated verifier checks the native completion flag and counters. See the [benchmark README](../../../benchmarks/elevator-saga/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
