# screeps-allocate-i04-standard

| | |
|---|---|
| Benchmark | Screeps |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `screeps` / `game-agent` |
| Family / instance | `allocate` / seed 0 |
| Oracle | `none` — All objectives verified on the native D4-2 layout with public orders within 420 ticks. No solution is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-tests:screeps` |

## Task
Upgrade the controller in W0N1 from level 1 to level 2 (200 progress). Adapt to the order issued at the end of tick 180. Meet both workers' assigned delivery and upgrade quotas. Meet the tick 299 checkpoint and finish the road at (35, 19) by adding the remaining 200 construction points.

## Difficulty
D4-2 allows 420 ticks and 900 seconds. See [exam design](../../../benchmarks/screeps/README.md) for the controls and scoring rule.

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

### Dispatch
Read `obs["observation"]["order"]`. It is `None` until the response to tick 180. From then on it contains `id`, `issued_at`, `deliveries`, `upgrades` and `checkpoint`. Adjust your next actions to the actual assignment. All work since the start counts. Each pair below gives minimums for A / B.

| ID | Deliver to spawn | Upgrade | Tick 299 requirement |
|---|---|---|---|
| 1 | 75 / 75 | 110 / 80 | Both deliveries, road 200, upgrades 40 / 0 |
| 2 | 75 / 75 | 95 / 95 | Both deliveries, road 200, combined upgrades 40 |
| 3 | 75 / 75 | 80 / 110 | Both deliveries, road 200, upgrades 0 / 30 |

### Checkpoint
Use the assigned row. The order's `checkpoint` gives minimum `built`, individual `upgraded` and `combined` upgrade points. Both delivery quotas apply too. The observation's separate `checkpoint` is `None` before tick 299. At that tick it permanently records actual `ticks`, `delivered`, `upgraded` and `built`. Later work cannot repair a missed checkpoint. Ending before tick 299 also misses it.

Score out of 100 = `0.75 * (25 U + 75 min(U, D, P, Q, R)) + 25 * success`. Cap ratios at 1. U is controller progress / 200, or 1 at level 2. D is the smaller of the two delivered amounts divided by their respective quotas. P and Q are A and B upgrade contributions divided by their respective quotas. R is `built / 200`. Success is 1 only at level 2 with every goal met, including the tick 299 checkpoint. Otherwise it is 0.
