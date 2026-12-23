# selenia-city-balance-i02-standard

| | |
|---|---|
| Benchmark | Selenia City |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `selenia_city` / `game-agent` |
| Family / instance | `balance` / seed 0 |
| Oracle | `none` — A reference network received 373484 points after 20 months in the Java referee. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-tests:selenia-city` |

## Task
Connect astronauts to matching lunar modules over 20 months. Each landing pad receives the same group every month after opening. A delivery earns 50 minus the number of travel days, plus 50 minus the number of earlier arrivals at that module this month (minimum bonus 0). Undelivered passengers leave at month end. Exam credit scales linearly up to full credit at 373484 native points.

Read `input_lines` in order. The first line gives resources. Each of three blocks starts with a count followed by that many rows. Routes list two endpoints and capacity (0 for a one-way teleporter). Pods list ID, stop count and stops. New buildings list type, ID, x and y. Landing pads (type 0) also list passenger count and desired types. Remember previously revealed buildings.

Submit one line per month, up to 4096 characters. Separate commands with semicolons.

- `TUBE a b` costs the distance multiplied by 10, rounded down. Tubes cannot cross or pass through other buildings. Each building accepts at most five tubes. A tube starts with capacity one pod per day. `UPGRADE a b` costs the original price times the new capacity.
- `TELEPORT a b` costs 5000 for a one-way link. A building can belong to only one teleporter. Tubes and teleporters are permanent.
- `POD id stop1 stop2 ...` costs 1000. Use IDs 1–500. A pod carries ten passengers and follows connected tubes, one per day. Repeat the first stop at the end to loop. `DESTROY id` removes a pod and returns 750.
- `WAIT` makes no changes. Unused resources earn 10% interest, rounded down.

Each month lasts 20 days. Passengers minimize the number of remaining tube rides, taking instantaneous teleporters that do not increase it and boarding pods only if the next stop reduces it. Lower pod IDs have priority. Pods return to their starting stops each month. A step rewards the increase in native points.

## Difficulty
Split traffic between two settlements with unequal loads and growing cross-town demand. See [exam design](../../../benchmarks/selenia_city/README.md) for the controls and scoring rule.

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
