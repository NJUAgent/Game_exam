# minigolfmania-pinball-i01-standard

| | |
|---|---|
| Benchmark | Mini Golf Mania |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Mini Golf Mania has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `minigolfmania` / `game-agent` |
| Family / instance | `pinball` / seed 42 |
| Oracle | `full` |
| Agent time budget | 180 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Sink the ball on Midway Pinball Alley (hole 5, par 4) in as few strokes as possible. You have at most 7 strokes. A birdie or better earns 1, par earns 0.8, and one, two or three strokes over par earn 0.6, 0.4 or 0.2 respectively. An unfinished hole earns zero. The reward arrives when the ball drops. Only full credit counts as success.

## Difficulty
The decision budget is 280.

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
