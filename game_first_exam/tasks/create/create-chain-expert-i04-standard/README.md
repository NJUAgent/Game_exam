# create-chain-expert-i04-standard

| | |
|---|---|
| Benchmark | CREATE |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: CREATE has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `create` / `game-agent` |
| Family / instance | `chain-expert` / seed 3 |
| Oracle | `none` — No solution file shipped (oracle = none). The four CREATE exams were run in a local Linux container against the pinned checkout with calibration controllers reaching each objective within the frozen budgets; initial hashes and validators are recorded in the benchmark README. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
In the hidden CREATE Chain level, make the marker ball pass its intermediate marker goal, then make the target pass its intermediate target goal, and finally reach the final goal; use at least two valid tool placements.

## Difficulty
Expert CREATE exam: a hidden custom multi-stage chain JSON level; both intermediate event order and final goal are validated by the verifier, not only the native goal flag (25-step calibrated budget).

## Reference solution
No solution file is shipped (`oracle = none`). A calibration controller placed two tools and hit marker goal step 3, target goal step 9 and final goal step 11; the initial state hash and exam validators were recorded from a real CREATE run. The frozen `initial_state_sha256` is calibrated from a real CREATE run; a different engine/tool/level build fails closed.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the extra CREATE validators accept the episode (`goal_hit`, target movement/hit where required, minimum real tool placements, zero invalid/blocked placements, and for Expert the ordered marker/target/final events), `native_steps` equals the accepted action count, and `native_max_steps` equals the frozen budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native arena; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
