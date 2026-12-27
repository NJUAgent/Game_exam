# shattered-stockade-i01-standard

| | |
|---|---|
| Benchmark | Shattered Pixel Dungeon · Static scouting |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Shattered Pixel Dungeon · Scouting has no privileged mode, PROTOCOL §2) |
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
Explore a single Shattered Pixel Dungeon floor as a flying scout. Reach the down stairs after taking one sample from each of enough distinct loose item piles to meet quota. You earn 1 for reaching the stairs with enough samples. Before completion you earn 0.3 times the fraction of the quota collected, capped at 0.3. A zero quota awards points only at the stairs. Your score survives the time or step limit. You cannot reset.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
