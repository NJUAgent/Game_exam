# microrts-light-rush-i01-standard

| | |
|---|---|
| Benchmark | MicroRTS |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: MicroRTS has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `microrts` / `commander` |
| Family / instance | `light-rush` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Native Gym-MicroRTS 0.6.0. Map `basesWorkers16x16.xml`, built-in opponent `lightRushAI`, 2000-cycle horizon.
The frozen Oracle is an action trace obtained from a native built-in reference bot and checked in replay.
The isolated verifier checks the native match outcome.

## Difficulty
Respond to light combat units while scheduling harvest, production and combat commands.

## Reference solution
A frozen native bot trajectory wins in 1169 cycles on the reference replay. The Oracle reads the checked trajectory from `solution/`.

## Verification
The separate verifier uses the sealed simulator result and checks the benchmark metric against the frozen instance.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
