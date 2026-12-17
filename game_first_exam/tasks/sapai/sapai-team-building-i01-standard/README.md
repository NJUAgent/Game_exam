# sapai-team-building-i01-standard

| | |
|---|---|
| Benchmark | SAPAI Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: SAPAI Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sapai` / `game-agent` |
| Family / instance | `team-building` / seed 0 |
| Oracle | `none` — No reference solution yet: the SAPAI Gym stack must be installed and calibrated first (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Build a legal five-pet team and win one battle against the frozen seeded opponent lineup. The episode ends when the native environment ends or the first win is achieved.

## Difficulty
First SAPAI Gym exam: shop/team management for one battle against a frozen seeded random opponent lineup within 100 actions.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated. The frozen `initial_state_sha256` is a calibration placeholder until a real sapai-gym installation is calibrated (see the benchmark README).

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the player's wins reach the frozen target, `native_steps` equals the accepted action count, `native_max_steps` equals the frozen action budget, and a truncation requires the native action budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the live state; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
