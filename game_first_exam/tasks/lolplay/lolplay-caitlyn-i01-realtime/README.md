# lolplay-caitlyn-i01-realtime

| | |
|---|---|
| Benchmark | LOLPlay |
| Mode | realtime (`game-realtime/external-1.0`) |
| Twin | — (none: LOLPlay has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `lolplay` / `game-agent` |
| Family / instance | `caitlyn` / seed 0 |
| Oracle | `none` — Requires one operator-authorized native custom game. |
| Agent time budget | 1320 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Control Caitlyn and reach at least 30 creep score (CS) within 600 seconds after setup.

## Difficulty
Use visual feedback while the native client continues running. There is no controllable game seed.

## Reference solution
No automated win policy is provided.

## Verification
The trusted native evaluator supplies the objective and the isolated verifier checks the task binding and threshold.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
