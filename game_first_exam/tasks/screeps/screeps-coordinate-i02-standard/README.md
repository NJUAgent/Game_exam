# screeps-coordinate-i02-standard

| | |
|---|---|
| Benchmark | Screeps |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `screeps` / `game-agent` |
| Family / instance | `coordinate` / seed 0 |
| Oracle | `none` — All objectives verified on the native S3-2 layout with public orders within 367 ticks. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-tests:screeps` |

## Task
Upgrade the controller in W0N1 from level 1 to level 2 (200 progress). A must deliver at least 50 energy to the spawn and B at least 100. A must contribute at least 120 upgrade points and B at least 60.

Score out of 100 = `0.75 * (25 U + 75 min(U, D, P, Q)) + 25 * success`. Cap ratios at 1. U is controller progress / 200, or 1 at level 2. D is the smaller of the two delivered amounts divided by their respective quotas. P and Q are A and B upgrade contributions divided by their respective quotas. Success is 1 only at level 2 with every goal met. Otherwise it is 0.

## Difficulty
S3-2 allows 367 ticks and 900 seconds. See [exam design](../../../benchmarks/screeps/README.md) for the controls and scoring rule.

## Reference solution
No solution is distributed with this task.

## Verification
The exam checks the sealed native metrics against the schedule, tick log and verifier result.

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
