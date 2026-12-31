# qwop-stop-and-go-i01-standard

| | |
|---|---|
| Benchmark | QWOP |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `qwop` / `game-agent` |
| Family / instance | `stop-and-go` / seed 3 |
| Oracle | `none` — The target was reached with legal actions in a local native run. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-qwop:1.0.1-runtime` |

## Task
Stay in the 8–10 m zone for at least 100 consecutive actions, including a stable run of 40 actions during that visit. Then reach 30 m.

Use the distance at the end of each action, including action "0". The zone includes both endpoints. A stable run is a sequence of consecutive actions inside the zone whose maximum distance minus minimum distance is at most 0.5 m. It can start at any step. Leaving the zone ends that visit. Waiting or observing adds no steps.

- Your best distance earns up to 20 points, linearly from 1 to 8 m.
- Each visit earns 0.5 points per action in its longest stable run (up to 40 actions) plus 0.2 points per consecutive action inside the zone (up to 100 actions). Stable actions count toward both. Only the highest combined score from a single visit counts.
- When a single visit first meets both requirements, your best distance on subsequent actions earns up to 40 points, linearly from 10 to 30 m. Earlier distance cannot earn these points.

## Difficulty
Hard · 3600 actions, 900 seconds. Only completed, non-falling actions earn credit. See the [exam rubric](../../../benchmarks/qwop/README.md).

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
| Instance seed | 3 |
