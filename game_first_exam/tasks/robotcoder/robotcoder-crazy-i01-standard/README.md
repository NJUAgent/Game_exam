# robotcoder-crazy-i01-standard

| | |
|---|---|
| Benchmark | Robot Coder |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Robot Coder has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `robotcoder` / `game-agent` |
| Family / instance | `crazy` / seed 42 |
| Oracle | `full` |
| Agent time budget | 33 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Clear these maps in order. Deliver all parcels on each map. From the second map onward, also return to the starting cell and face the starting direction. Welcome! (map 3) allows 15 symbols, 14 ticks and 0 loops. Crazy (map 23) allows 230 symbols, 326 ticks and 9 loops. Reserve one run decision per map.

## Difficulty
The decision budget is 247.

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
