# chess-research-italian-s-standard

| | |
|---|---|
| Benchmark | Chess Research |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Chess has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `chess-research` / `game-agent` |
| Family / instance | `research-s` / seed 88134005 |
| Oracle | `none` — Research component replays are external to agent tasks. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win as White from the frozen italian opening against `negamax-ab-2000-v1`. The eight setup plies are visible in the public history. See the [suite audit](../README.md).

## Difficulty
Fixed-opponent research condition. Calibration measures policy-versus-policy strength on independent openings.

## Reference solution
Research controllers and evidence are external to the task.

## Verification
The separate verifier independently replays the recorded native action IDs and recomputes every Black reply.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
