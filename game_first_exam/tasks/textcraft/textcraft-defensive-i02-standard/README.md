# textcraft-defensive-i02-standard

| | |
|---|---|
| Benchmark | TextCraft |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: TextCraft has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `textcraft` / `game-agent` |
| Family / instance | `defensive` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win as player 1 on Bottleneck against the native Defensive bot. Both sides commit orders simultaneously on a 32×32 map.

## Difficulty
This is the Bottleneck map in the Defensive opponent family. Results are paired by map.

## Reference solution
The reference replays 131 ticks recorded from the native Rush bot on the frozen map. Only the simulator has the engine.

## Verification
The verifier checks the native winner, surviving command centers, tick count and terminal reward. See [suite notes](../README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
