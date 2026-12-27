# curling-corners-i01-standard

| | |
|---|---|
| Benchmark | Curling Simulator |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Curling Simulator has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `curling` / `game-agent` |
| Family / instance | `corners` / seed 0 |
| Oracle | `full` |
| Agent time budget | 130 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Earn gold on guard-02 and gold on guard-03. Each drill allows up to 3 attempts.

## Difficulty
You have 192 control decisions. A delivery consumes several decisions.

## Reference solution
The reference replays 14 public commands.

## Verification
The two shots are graded independently by the best medal earned across retries. No medal, bronze, silver and gold are worth 0, 1, 2 and 4 points. Each drill earns half the ratio of its points to its goal, capped at half the task score. Progress is retained at the limit.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
