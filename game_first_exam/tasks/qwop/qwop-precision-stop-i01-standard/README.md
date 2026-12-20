# qwop-precision-stop-i01-standard

| | |
|---|---|
| Benchmark | QWOP |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `qwop` / `game-agent` |
| Family / instance | `precision-stop` / seed 2 |
| Oracle | `none` — The target was reached with legal actions in a local native run. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-qwop:1.0.1-runtime` |

## Task
Hold a stable position in the 8–10 m zone for 40 consecutive actions.

Use the distance at the end of each action, including action "0". The zone includes both endpoints. A stable run is a sequence of consecutive actions inside the zone whose maximum distance minus minimum distance is at most 0.5 m. It can start at any step. Leaving the zone ends that visit. Waiting or observing adds no steps.

Your best distance earns up to 30 points, linearly from 1 to 8 m. Your longest stable run earns 1.75 points per action, up to 70 points for 40 actions.

## Difficulty
Medium · 1200 actions, 900 seconds. Only completed, non-falling actions earn credit. See the [exam rubric](../../../benchmarks/qwop/README.md).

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
| Instance seed | 2 |
