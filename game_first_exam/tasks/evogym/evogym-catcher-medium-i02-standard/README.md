# evogym-catcher-medium-i02-standard

| | |
|---|---|
| Benchmark | Evolution Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Evolution Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `evogym` / `game-agent` |
| Family / instance | `catcher-medium` / seed 1 |
| Oracle | `none` — Local EvoGym 2.0.0 calibration passed Walker, Catcher, PlatformJumper and Climber at steps 307, 165, 719 and 143 respectively. No solution file is shipped. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
Catch the falling package in the native EvoGym Catcher task and keep its centre of mass at or above 0.50 m for at least 50 consecutive steps after it has descended.

## Difficulty
Medium Evolution Gym exam: native Catcher-v0 with a fixed 6x16 soft robot, fixed drop state and a 50-step hold validator independent of native termination.

## Reference solution
No solution file is shipped (`oracle = none`). The frozen reference controller holds the package above 0.50 m for 50 consecutive steps at step 165; the initial state hash was recorded from a real EvoGym run. The frozen `initial_state_sha256` is calibrated from a real EvoGym run; changing the body profile, seed, engine build or thresholds fails closed.

## Verification
The verifier checks package descent and the best consecutive hold. It checks the sealed live metrics, native failure status, step count, actuator count and budget. The objective earns 100 points on success and 0 otherwise. The audit video does not affect scoring.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
