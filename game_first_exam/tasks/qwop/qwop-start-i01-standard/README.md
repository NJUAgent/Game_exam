# qwop-start-i01-standard

| | |
|---|---|
| Benchmark | QWOP |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `qwop` / `game-agent` |
| Family / instance | `start` / seed 1 |
| Oracle | `none` — The target was reached with legal actions in a local native run. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-qwop:1.0.1-runtime` |

## Task
Reach 5 m in the first 300 actions. Your best distance earns 0 points at or below 1 m and 100 at or above 5 m, with linear credit in between.

## Difficulty
Easy · 300 actions, 900 seconds. Only completed, non-falling actions earn credit. See the [exam rubric](../../../benchmarks/qwop/README.md).

## Reference solution
No solution is distributed with this task.

## Verification
The isolated grader checks the simulator's sealed trajectory and native metrics. The suite rubric aggregates these measurements across the scheduled trials.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 4 GiB | 512 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details
| | |
|---|---|
| Protocol | game-standard/2.2 |
| Instance seed | 1 |
