# llm-racing-smoke-i01-standard

| | |
|---|---|
| Benchmark | LLM Racing |
| Mode | standard (`game-submission/1.0`) |
| Twin | — (none: LLM Racing has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `llm_racing` / `game-agent` |
| Family / instance | `smoke` / seed 2026 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Drive one valid flying lap on each of 2 circuits with a single JavaScript driver.

## Difficulty
Continuous steering and braking across different geometries.

## Reference solution
The oracle adjusts the public curvature and braking targets to produce a feasible driver.

## Verification
The offline verifier runs each circuit once for an eligible submission and emits native replays, a review video and `event.json`. Count valid circuits (0–2). No smoke result enters the championship.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details

### Agent
Only `coding` is supported. The Agent tests and saves a JavaScript module. Only that module receives the 50 Hz telemetry and returns controls. There is no screen or live per-step model interface.
