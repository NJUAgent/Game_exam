# opus-magnum-multi-output-i02-standard

| | |
|---|---|
| Benchmark | Opus Magnum |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `opus_magnum` / `game-agent` |
| Family / instance | `multi-output` / seed 0 |
| Oracle | `none` — Two different machines solved this puzzle in omsim with zero overlap and unique ports. No solution files are bundled. |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-omsim:7f2f447` |

## Task
Build one machine that delivers at least 6 copies of each required product in a single omsim run. Convert Water–Fire–Earth and Air–Water into Water–Salt–Air (120-degree bend at Salt) and Earth–Water. Calcification is available. All bonds are single. Chains are straight unless specified.

Use one input port for each reagent ID (0–1) and one standard output port for each product ID (0–1). Use `out-std` for every output. The omsim metrics `overlap`, `duplicate reagents` and `duplicate products` must all be zero.

The agent image includes the pinned `omsim` CLI, GCC, C headers and Make for local testing. Only client submissions count. On timeout or a confirmed model output cutoff, the sealed game state determines the score.

## Difficulty
O2 · Conversion. Combine calcification and a bent chain with a second output. See the [exam rules](../../../benchmarks/opus_magnum/README.md) for the two scoring families and three diagnostic levels.

## Reference solution
No solution is distributed with this task.

## Verification
The first valid machine earns full credit. A failed episode earns zero. The isolated grader checks the sealed result for this puzzle. The exam counts three independent attempts per puzzle.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details
| | |
|---|---|
| Protocol | game-standard/2.2 |
| Instance seed | 0 |
