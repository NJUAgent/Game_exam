# mk64-luigi-target-i03-standard

| | |
|---|---|
| Benchmark | Mario Kart 64 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Mario Kart 64 has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `mk64` / `game-agent` |
| Family / instance | `luigi-target` / seed 2 |
| Oracle | `none` — No reference solution yet: the Mario Kart 64 deployment (ROM, emulator and display) must be calibrated first (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Complete all three laps of Luigi Raceway in the native Time Trial mode inside the frozen target time. The target time is an instance field; the native race must finish and the measured race time must not exceed it.

## Difficulty
Third Mario Kart 64 exam: a faster three-lap race against a frozen target time; the target time is a calibration placeholder until measured on the real game.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated; target_time_s=150 is a placeholder to calibrate. The frozen `initial_state_sha256` is a calibration placeholder until a real emulator and ROM are calibrated (see the benchmark README).

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the native race evidence matches the family (lap counter / race end / measured time against the frozen target), `native_steps` equals the accepted frame count, `native_max_steps` equals the frozen frame budget, and a truncation requires the native frame budget. It does not replay the trajectory.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
