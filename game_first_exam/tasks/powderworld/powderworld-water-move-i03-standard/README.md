# powderworld-water-move-i03-standard

| | |
|---|---|
| Benchmark | Powderworld |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `powderworld` / `game-agent` |
| Family / instance | `water-move` / seed 1012 |
| Oracle | `none` — Local 200-step controls established the waiting baseline and an attainable reference. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-tests:powderworld` |

## Task
The sources have different elevations, both below the rim of the container. Direct water into the marked container. Maximize the number of water cells inside it throughout the episode. Water, ice and cloner are disabled.

## Difficulty
Hard · H06. This instance uses `PWTaskGenWaterMove` with a limit of 200 actions and 900 seconds. See the [exam rubric](../../../benchmarks/powderworld/README.md).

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
| Instance seed | 1012 |
