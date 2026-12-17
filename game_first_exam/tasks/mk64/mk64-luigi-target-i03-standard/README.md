# mk64-luigi-target-i03-standard

| | |
|---|---|
| Benchmark | Mario Kart 64 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Mario Kart 64 has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `mk64` / `game-agent` |
| Family / instance | `luigi-target` / seed 2 |
| Oracle | `none` — No reference solution yet: the Mario Kart 64 Hard/Expert time and hidden-course validators are implemented; live calibration needs a legally obtained ROM, emulator/display and recorded expert trajectories (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Finish three laps of Luigi Raceway in the native Time Trial mode within 1.25x the frozen expert reference time (the frozen target time is 150 s in this instance) with a 180 s game-time budget.

## Difficulty
Hard Mario Kart 64 exam: optimize driving lines, speed control and lap consistency to beat the 1.25x expert reference time on Luigi Raceway.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated; target_time_s=150 and expert_reference_time_s=120 are placeholders until a valid expert trajectory is recorded and calibrated. The frozen `initial_state_sha256` is a calibration placeholder; the simulator fails closed until calibrated against a real emulator and ROM.

## Verification
The target is 1.25x the frozen expert reference time; a valid expert trajectory must be recorded to calibrate the reference/target times. The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded validator holds (lap counter for Easy; finished three laps for Medium; finished three laps within the frozen target time for Hard; all hidden courses finished three laps inside their own frozen time limits for Expert), `native_steps` equals the accepted frame count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native emulator screen; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
