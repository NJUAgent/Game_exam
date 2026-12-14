# dsle-asylum-25pct-i01-standard

| | |
|---|---|
| Benchmark | DSLE |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: DSLE has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `dsle` / `game-agent` |
| Family / instance | `asylum-25pct` / seed 0 |
| Oracle | `none` — No reference solution yet: the live DSLE deployment must be calibrated first (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Deal at least 25% of the Asylum Demon's health as damage on the boosted scenario save.

## Difficulty
Describe this game's task-specific difficulty in its README.

## Reference solution
See `solution/`.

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
