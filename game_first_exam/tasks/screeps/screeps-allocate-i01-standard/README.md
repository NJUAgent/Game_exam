# screeps-allocate-i01-standard

| | |
|---|---|
| Benchmark | Screeps |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `screeps` / `game-agent` |
| Family / instance | `allocate` / seed 0 |
| Oracle | `none` — All objectives verified on the native A4 layout with public orders within 407 ticks. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-tests:screeps` |

## Task
Upgrade the controller in W0N1 from level 1 to level 2 (200 progress). A must deliver at least 50 energy to the spawn and B at least 100. A must contribute at least 120 upgrade points and B at least 70. Meet the tick 299 checkpoint and finish the road at (24, 20) by adding the remaining 100 construction points.

## Difficulty
A4 allows 407 ticks and 900 seconds. See [exam design](../../../benchmarks/screeps/README.md) for the controls and scoring rule.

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

### Checkpoint
By the end of tick 299 both deliveries must be complete, the road must have 100 new points and upgrades must be at least 70 for A and 20 for B. The observation's separate `checkpoint` is `None` before tick 299. At that tick it permanently records actual `ticks`, `delivered`, `upgraded` and `built`. Later work cannot repair a missed checkpoint. Ending before tick 299 also misses it.

Score out of 100 = `0.75 * (25 U + 75 min(U, D, P, Q, R)) + 25 * success`. Cap ratios at 1. U is controller progress / 200, or 1 at level 2. D is the smaller of the two delivered amounts divided by their respective quotas. P and Q are A and B upgrade contributions divided by their respective quotas. R is `built / 100`. Success is 1 only at level 2 with every goal met, including the tick 299 checkpoint. Otherwise it is 0.
