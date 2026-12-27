# connectfour-match-i01-standard

| | |
|---|---|
| Benchmark | PettingZoo Connect Four |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Connect Four has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `connectfour` / `game-agent` |
| Family / instance | `fixed-opponent` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play three games as Red against a player that takes immediate wins, blocks immediate threats and otherwise chooses a seeded legal column.

## Difficulty
Red moves first. Yellow opens in columns 3, 2 and 4 respectively, then uses its stated policy. Drop a token in column 0 through 6 to connect four horizontally, vertically or diagonally. Each game allows 21 Red decisions. A win contributes 1/3 to the task score. A loss, draw, illegal drop or unplayed game contributes zero. The same program continues on a fresh board after each result. The suite averages win rates across all five opponents.

## Reference solution
The oracle submits legal actions through GameClient on the live simulator.

## Verification
The isolated verifier checks the simulator metrics and recomputes the primary score.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
