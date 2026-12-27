# evogym-climber-expert-i04-standard

| | |
|---|---|
| Benchmark | Evolution Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Evolution Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `evogym` / `game-agent` |
| Family / instance | `climber-expert` / seed 3 |
| Oracle | `none` — Local EvoGym 2.0.0 calibration passed Walker, Catcher, PlatformJumper and Climber at steps 307, 198, 719 and 143 respectively. No solution file is shipped. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
Climb the pipe and stay above the target while bracing against both walls for 30 consecutive steps.

## Difficulty
Your robot starts at COM (0.35, 0.35). All positions are in metres. The top and bottom rows each have five horizontal actuators. Each of the three middle rows has five vertical actuators.

For 30 consecutive steps, meet all three conditions.
- Raise your centre of mass (COM) to y ≥ 1.30.
- Keep your lowest vertex at y ≥ 0.95.
- Reach both pipe walls at x = 0.10 and 0.60. The leftmost vertex must be at x ≤ 0.105 and the rightmost at x ≥ 0.595.

## Reference solution
A local calibration run met this objective at step 143 in the native simulator. No solution file is shipped.

## Verification
The verifier recounts consecutive height and wall proximity samples. It checks the sealed live metrics, native failure status, step count, actuator count and budget. The objective earns 100 points on success and 0 otherwise. The audit video does not affect scoring.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
