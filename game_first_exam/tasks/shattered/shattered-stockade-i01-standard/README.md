# shattered-stockade-i01-standard

| | |
|---|---|
| Benchmark | Shattered Pixel Dungeon · Single-floor expeditions |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Shattered Pixel Dungeon · Single-floor expeditions has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `shattered` / `game-agent` |
| Family / instance | `stockade` / seed 42 |
| Oracle | `full` |
| Agent time budget | 80 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Collect loot at 2 distinct floor locations and reach the down stairs on floor 7.

## Difficulty
The decision budget is 35.

## Reference solution
The oracle replays a route through the public client.

## Verification
Reach the down stairs alive after collecting from at least the required number of distinct loose pile locations. A successful extraction earns 1. Otherwise the score is 0.3 times the fraction of the quota collected, capped at 0.3. With a zero quota the only points are for extraction. Death, a time limit or a decision limit preserves partial credit. You cannot reset.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
