# evogym-walker-easy-i01-standard

| | |
|---|---|
| Benchmark | Evolution Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Evolution Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `evogym` / `game-agent` |
| Family / instance | `walker-easy` / seed 0 |
| Oracle | `none` — Local EvoGym 2.0.0 calibration passed Walker, Catcher, PlatformJumper and Climber at steps 307, 165, 719 and 143 respectively. No solution file is shipped. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
Drive the fixed EvoGym Walker robot so its centre of mass reaches the frozen target x threshold (0.40 m) within the 500-step budget.

## Difficulty
Easy Evolution Gym exam: native Walker-v0, fixed robot body, continuous actuator control and a calibrated progress threshold.

## Reference solution
No solution file is shipped (`oracle = none`). The frozen reference controller (periodic 3-actuator wave) reaches the target at step 307; the initial state hash was recorded from a real EvoGym run. The frozen `initial_state_sha256` is calibrated from a real EvoGym run; changing the body profile, seed, engine build or thresholds fails closed.

## Verification
The verifier checks maximum COM x. It checks the sealed live metrics, native failure status, step count, actuator count and budget. The objective earns 100 points on success and 0 otherwise. The audit video does not affect scoring.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
