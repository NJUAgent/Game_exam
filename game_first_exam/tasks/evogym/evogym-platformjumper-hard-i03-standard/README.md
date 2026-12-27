# evogym-platformjumper-hard-i03-standard

| | |
|---|---|
| Benchmark | Evolution Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Evolution Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `evogym` / `game-agent` |
| Family / instance | `platformjumper-hard` / seed 2 |
| Oracle | `none` — Local EvoGym 2.0.0 calibration passed Walker, Catcher, PlatformJumper and Climber at steps 307, 165, 719 and 143 respectively. No solution file is shipped. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
Jump across the first gap and land on the second platform for 20 consecutive steps.

## Difficulty
Your robot starts at COM (0.25, 0.75). All positions are in metres. The top row has three horizontal actuators. Each leg has two vertical actuators.

- Get your centre of mass (COM) over the gap with x in [2.00, 2.10] and your lowest vertex above 0.81.
- On 20 consecutive later steps, keep COM x ≥ 2.35, every vertex within x ∈ [2.10, 3.10] and the lowest vertex within 0.01 of y = 0.80.
- Keep COM y ≥ 0.40 throughout the episode.

## Reference solution
A local calibration run met this objective at step 719 in the native simulator. No solution file is shipped.

## Verification
The verifier checks the airborne crossing, minimum COM height and subsequent consecutive landing samples. It checks the sealed live metrics, native failure status, step count, actuator count and budget. The objective earns 100 points on success and 0 otherwise. The audit video does not affect scoring.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
