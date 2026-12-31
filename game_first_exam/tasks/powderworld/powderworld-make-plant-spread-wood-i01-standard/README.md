# powderworld-make-plant-spread-wood-i01-standard

| | |
|---|---|
| Benchmark | Powderworld |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `powderworld` / `game-agent` |
| Family / instance | `make-plant-spread-wood` / seed 119 |
| Oracle | `none` — Local 200-step controls established the waiting baseline and an attainable reference. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-tests:powderworld` |

## Task
The only initial vegetation is a small patch near the lower right corner. Spread the initial vegetation. Maximize the total number of plant cells throughout the episode. Plant, water, ice and cloner are disabled.

## Difficulty
Medium · M04. This instance uses `PWTaskGenMakePlantSpreadWood` with a limit of 200 actions and 900 seconds. See the [exam rubric](../../../benchmarks/powderworld/README.md).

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
| Instance seed | 119 |
