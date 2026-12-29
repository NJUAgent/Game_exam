# gym-sailing-discrete-tack-i01-standard

| | |
|---|---|
| Benchmark | Gym Sailing |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Gym Sailing has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `gym-sailing` / `game-agent` |
| Family / instance | `discrete-tack` / seed 12 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
The sailboat starts nearly head-to-wind. Get underway and reach the buoy using only three rudder settings.

## Difficulty
The action budget is 1140 steps. The native simulator also has a 3000-step limit.

## Reference solution
The oracle uses a feedback controller that sails two legs.

## Verification
The isolated verifier checks native termination and distance. See the [benchmark README](../../../benchmarks/gym-sailing/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
