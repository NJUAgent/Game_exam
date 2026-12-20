# little-alchemy2-moon-mission-i01-standard

| | |
|---|---|
| Benchmark | Little Alchemy 2 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `little_alchemy2` / `game-agent` |
| Family / instance | `planning` / seed 0 |
| Oracle | `none` — Full credit is reachable in the frozen simulator. No solution is distributed. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-local:little-alchemy2-assets-d6a685c` |

## Task
Moon Mission. Collect the following targets in any order during the same episode. moon (10 points). rocket (15 points). space station (20 points). astronaut (20 points). moon rover (35 points).

## Difficulty
L3 · 100 combinations. See the [exam rules](../../../benchmarks/little_alchemy2/README.md) for the scoring and local asset requirements.

## Reference solution
No solution is distributed with this task.

## Verification
The isolated verifier checks the sealed final inventory and recomputes credit. The exam scorer also checks the episode, task locks and Harbor rewards.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
