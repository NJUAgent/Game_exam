# coinrun-hard-i01-standard

| | |
|---|---|
| Benchmark | CoinRun |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this release evaluates a single action-stepped visual episode) |
| Simulator / robot | `coinrun` / `game-agent` |
| Family / instance | `coinrun-hard` / seed 16 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10.18-slim-bookworm@sha256:445b9efb2c047a7ccdb30d293fd6b1aa0f62a55062dc2b69051df91e10848749` |

## Task
Collect the native coin. Native hard mode, seed 16, native 1000-action timeout, one episode.

## Difficulty
Uncalibrated smoke instance. Continuous RIGHT and RIGHT_UP both fail on this seed; a periodic controller succeeds. Model difficulty requires cross-review and evaluation.

## Reference solution
The frozen reference uses 98 native actions and earns native return 10. Reference files remain on the oracle side.

## Verification
The isolated verifier checks trusted completion, native return, step count and instance binding. The terminal image retains the last pre-action frame because Gym3 automatically resets at the native boundary. Serialized state enters internal audit fingerprints.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
