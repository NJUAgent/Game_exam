# science-birds-novelty-medium-i02-standard

| | |
|---|---|
| Benchmark | Science Birds Novelty |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `science_birds_novelty` / `game-agent` |
| Family / instance | `novelty` / seed 0 |
| Oracle | `none` — The GPI returned native points and a terminal loss in the fixed-shot control. No winning replay is bundled. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-science-birds-novelty:1bc38e50-rgb-ws` |

## Task
Clear all pigs with the birds on the sling. Choose a release point on the 640 × 480 screenshot and an optional tap delay for each shot. A win earns 100 points. Otherwise native damage earns up to 40 points. See [the task instructions](instruction.md) for controls and feedback.

## Difficulty
The medium instance allows 8 actions and 600 seconds. See [exam design](../../../benchmarks/science_birds_novelty/README.md) for the controls and scoring rule.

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
| Instance seed | 0 |
