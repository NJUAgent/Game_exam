# orbitwars-rush-i01-standard

| | |
|---|---|
| Benchmark | Orbit Wars |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Orbit Wars has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `orbitwars` / `game-agent` |
| Family / instance | `rush` / seed 16 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Finish first outright against three native starter bots and own at least 15 non-comet planets at the end of this 60-turn match.

## Difficulty
Lead moving targets and expand quickly without wasting production.

## Reference solution
The oracle uses the public client. The isolated verifier checks the result against native metrics.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
