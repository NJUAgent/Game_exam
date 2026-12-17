# mk64-three-courses-i04-standard

| | |
|---|---|
| Benchmark | Mario Kart 64 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Mario Kart 64 has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `mk64` / `game-agent` |
| Family / instance | `three-courses` / seed 3 |
| Oracle | `none` — No reference solution yet: the Mario Kart 64 Hard/Expert time and hidden-course validators are implemented; live calibration needs a legally obtained ROM, emulator/display and recorded expert trajectories (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
This episode runs three consecutive three-lap Time Trial races on three different courses inside the same episode, with one program; finish three laps on every course within that course's frozen time limit (the course names and limits are hidden test data in the frozen instance).

## Difficulty
Expert Mario Kart 64 exam: one frozen program must generalize across three different hidden courses and time limits; per-course driving lines and speed control must be generalized, not tuned to a single public track.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated; the hidden course list and the target times [180, 200, 220] s are placeholders until valid expert trajectories are recorded; the course menu/course selection is native upstream functionality and is not yet validated against a ROM. The frozen `initial_state_sha256` is a calibration placeholder; the simulator fails closed until calibrated against a real emulator and ROM.

## Verification
The episode runs three consecutive three-lap races on hidden courses in one episode (54000 control-step total budget, 18000 control steps / 300 s at assumed 60 Hz per course); the course list and per-course targets are frozen test data in the instance and are not disclosed in the instruction or observation. The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded validator holds (lap counter for Easy; finished three laps for Medium; finished three laps within the frozen target time for Hard; all hidden courses finished three laps inside their own frozen time limits for Expert), `native_steps` equals the accepted frame count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native emulator screen; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
