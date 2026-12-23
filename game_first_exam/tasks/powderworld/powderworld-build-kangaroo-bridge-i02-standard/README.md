# powderworld-build-kangaroo-bridge-i02-standard

| | |
|---|---|
| Benchmark | Powderworld |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `powderworld` / `game-agent` |
| Family / instance | `build-kangaroo-bridge` / seed 13 |
| Oracle | `none` — Local 200-step controls established the waiting baseline and an attainable reference. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-tests:powderworld` |

## Task
There are 13 kangaroo cells. The goal opening is 32 cells below the starting ledge. Help the kangaroos cross the gap and stay in the marked region. Each kangaroo cell inside the goal counts on every step. Kangaroo and cloner are disabled.

## Difficulty
Medium · M02. This instance uses `PWTaskGenBuildKangarooBridge` with a limit of 200 actions and 900 seconds. See the [exam rubric](../../../benchmarks/powderworld/README.md).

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
| Instance seed | 13 |
