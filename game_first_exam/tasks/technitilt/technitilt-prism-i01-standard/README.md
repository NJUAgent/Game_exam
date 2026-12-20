# technitilt-prism-i01-standard

| | |
|---|---|
| Benchmark | Technicolor Tilt |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Technicolor Tilt has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `technitilt` / `game-agent` |
| Family / instance | `prism` / seed 42 |
| Oracle | `full` |
| Agent time budget | 300 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Start on table 1 and maximize boss defeats and native points in one five-boss run.

Defeat up to five consecutive bosses in one run. Each boss defeated earns 12 points. Native points earn another 40 × min(points / 50,000, 1). The normalized score is the sum divided by 100. Full credit requires all five bosses and at least 50,000 native points. A loss or budget stop retains credit based on the final state.

## Difficulty
The decision budget is 1250. Tables alternate after each boss.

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
