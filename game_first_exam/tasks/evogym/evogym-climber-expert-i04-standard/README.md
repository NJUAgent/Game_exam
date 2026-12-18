# evogym-climber-expert-i04-standard

| | |
|---|---|
| Benchmark | Evolution Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Evolution Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `evogym` / `game-agent` |
| Family / instance | `climber-expert` / seed 3 |
| Oracle | `none` — No solution file shipped (oracle = none). The four EvoGym exams were run in a local Linux container against evogym==2.0.0 with frozen reference controllers reaching each objective at steps 307/163/649/916; initial hashes and validators are recorded in the benchmark README. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
Control the fixed EvoGym Climber-v2 robot so its centre-of-mass height reaches the frozen target_height threshold (0.225 m) within the 1000-step budget without an unstable simulation.

## Difficulty
Expert Evolution Gym exam: native Climber-v2 continuous control with a frozen body and an independent height-progress validator; the threshold is calibrated from the frozen reference controller (80% of its climb above start).

## Reference solution
No solution file is shipped (`oracle = none`). The frozen reference controller reaches COM y 0.226 at step 916; the initial state hash was recorded from a real EvoGym run. The frozen `initial_state_sha256` is calibrated from a real EvoGym run; changing the body profile, seed, engine build or thresholds fails closed.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the extra EvoGym validators accept the episode (`max_com_x`/`max_com_y`/Catcher `best_hold_streak` with `descended`, PlatformJumper no-fall `min_com_y >= 0.4`, and no native failure termination), `native_steps` equals the accepted action count, `action_dim` matches the frozen robot, and `native_max_steps` equals the frozen budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native EvoGym EvoViewer under Xvfb; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
