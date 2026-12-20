# sushipaws-champion-i01-standard

| | |
|---|---|
| Benchmark | Sushi Paws |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Sushi Paws has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sushipaws` / `game-agent` |
| Family / instance | `champion` / seed 46 |
| Oracle | `full` |
| Agent time budget | 150 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play a full round against all three rivals on seed 46. Your final place earns 50, 20, 10 or 0 points for first through fourth. Add your percentage of all four scores, capped at 50 points. For example, second with a 25% share earns 45/100. Before the round ends, only the share counts, multiplied by elapsed ticks divided by 4501. You must eat at least one scoring dish to earn any points, even if a random bonus awards points.

## Difficulty
301 decisions with seed 46.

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
