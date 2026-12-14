# football-pass-and-finish-i01-standard

| | |
|---|---|
| Benchmark | Google Research Football |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Google Research Football has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `football` / `footballer` |
| Family / instance | `pass-and-finish` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Google Research Football 2.10.3, native Academy scenario `academy_pass_and_shoot_with_keeper`, seed 42.

## Difficulty
Score in the configured Academy situation with one controlled player and native opponents.

## Reference solution
The checked trajectory scores a goal in the frozen scenario.

## Verification
The separate verifier checks the engine scoreboard and goal reward.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 2 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
