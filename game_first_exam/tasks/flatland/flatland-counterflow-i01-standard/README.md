# flatland-counterflow-i01-standard

| | |
|---|---|
| Benchmark | Flatland |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Flatland has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `flatland` / `game-agent` |
| Family / instance | `counterflow` / seed 202 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Dispatch all 20 trains by tick 175 while meeting every public operating constraint.

## Difficulty
Plan opposing movements between (7, 9) and (11, 11). Five trains have scheduled stops at those two ends in one order and eight in reverse order. The seven-cell link has intermittent closures. Use the published graph to avoid blocking an approaching train. 40 station calls, 74 track closures and 10 arrival-gap constraints.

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
