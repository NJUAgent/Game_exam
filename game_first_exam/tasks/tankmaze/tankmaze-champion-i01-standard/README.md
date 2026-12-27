# tankmaze-champion-i01-standard

| | |
|---|---|
| Benchmark | Tank Maze Duel |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Tank Maze Duel has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `tankmaze` / `game-agent` |
| Family / instance | `champion` / seed 42 |
| Oracle | `full` |
| Agent time budget | 210 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play a full match on Crossroads against Veteran and maximize your share of the points. At the native finish your score is your points divided by the combined points. A 0–0 finish earns zero. For an unfinished match divide by the larger of 10 and the combined points. A 10–5 finish earns 2/3, a 5–10 loss earns 1/3 and stopping at 1–0 earns 1/10.

## Difficulty
155 decisions. Public schedule seed 42, gameplay stream 77.

## Reference solution
The oracle replays a route through the public client.

## Verification
The verifier checks the sealed episode and the game-specific metrics.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
