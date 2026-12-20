# lunarlander-reserve-i01-standard

| | |
|---|---|
| Benchmark | LunarLander |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: LunarLander has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `lunarlander` / `game-agent` |
| Family / instance | `reserve` / seed 19 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Land safely. Full credit requires return ≥ 235, absolute final offset ≤ 0.03, approach speed ≤ 0.15, absolute approach tilt ≤ 0.08, fuel used ≤ 980.

## Difficulty
Complete the published objectives within 260 decisions.

## Reference solution
The oracle uses the public client and settles in 199 decisions. The isolated verifier checks the result against native metrics.

## Verification
See `tests/test.sh`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
