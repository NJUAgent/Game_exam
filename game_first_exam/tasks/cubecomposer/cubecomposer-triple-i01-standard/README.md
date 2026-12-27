# cubecomposer-triple-i01-standard

| | |
|---|---|
| Benchmark | Cube Composer |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Cube Composer has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `cubecomposer` / `game-agent` |
| Family / instance | `triple` / seed 42 |
| Oracle | `full` |
| Agent time budget | 46 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Choose from 14 transformations per level to match two pairs of walls, then two sets of three walls.

## Difficulty
The four levels share 46 decisions. Each wall can be solved in fewer operations on its own than all walls together. The simulator loads the frozen boards in [levels.json](environment/sim/levels.json).

## Reference solution
The oracle replays a route through the public client.

## Verification
Each of four levels is worth one quarter. An unfinished level earns zero. A match earns 70% of its share plus 30% times the shortest possible program length divided by the final program length. Undo removes an edit from that length but still costs a decision. Progress survives the decision or time limit.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
