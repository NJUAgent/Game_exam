# evogym-catcher-medium-i02-standard

| | |
|---|---|
| Benchmark | Evolution Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Evolution Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `evogym` / `game-agent` |
| Family / instance | `catcher-medium` / seed 1 |
| Oracle | `none` — Local EvoGym 2.0.0 calibration passed Walker, Catcher, PlatformJumper and Climber at steps 307, 198, 719 and 143 respectively. No solution file is shipped. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
Drive the tray right by 0.20 m before the package descends below 1.00 m. Catch it without a floor drop and maintain support for 50 consecutive steps. See [instructions](instruction.md) for the geometry.

## Difficulty
Medium. The native Catcher-v0 robot uses a 6×6 tray body with 12 actuators. Neutral controls miss the falling package.

## Reference solution
No solution file is shipped (`oracle = none`). A local control sequence reached the objective at step 198. The instance pins the initial state recorded in EvoGym.

## Verification
The separate verifier checks the sealed approach and clearance samples, recomputes the hold streak and checks native failure status, step count, actuator count and budget. Passing earns 100 points. Other valid attempts earn 0. Video does not affect scoring.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
