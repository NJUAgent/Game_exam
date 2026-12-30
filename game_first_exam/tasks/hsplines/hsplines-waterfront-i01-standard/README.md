# hsplines-waterfront-i01-standard

| | |
|---|---|
| Benchmark | Hallucinating Splines |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Hallucinating Splines has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `hsplines` / `game-agent` |
| Family / instance | `waterfront` / seed 123 |
| Oracle | `full` — The public client builds a powered road-connected district and reaches the horizon with residents. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Grow a city for 120 months in at most 1024 commands. Two independent rankings use the final native population and city score. A completed empty city has 0 people and 500 points.

## Difficulty
The fixed map and horizon define a single planning problem. Compare trials within this task only.

## Reference solution
The public client builds a powered road-connected district and reaches the horizon with residents. The policy builds coal power, wiring, three zones and road access, then advances one year at a time. It demonstrates completion without claiming optimality.

## Verification
The isolated verifier checks live evidence including census totals, native score, budget, city clock, bankruptcy and horizon completion. The reward indicates completion only. See the parent directory for reporting instructions.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
