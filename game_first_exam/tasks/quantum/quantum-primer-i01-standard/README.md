# quantum-primer-i01-standard

| | |
|---|---|
| Benchmark | Quantum Game with Photons · Fixed sockets |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Quantum Game with Photons has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `quantum` / `game-agent` |
| Family / instance | `primer` / seed 42 |
| Oracle | `full` |
| Agent time budget | 180 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Steer a single beam through progressively longer mirror paths.

## Difficulty
The four levels share 42 decisions.

## Reference solution
The oracle replays a route through the public client.

## Verification
Each of four boards earns 0.25 when solved. Progress survives the decision or time limit. The task ends on the fourth pass.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
