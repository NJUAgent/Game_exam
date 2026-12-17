# sapai-team-building-i01-standard

| | |
|---|---|
| Benchmark | SAPAI Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: SAPAI Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sapai` / `game-agent` |
| Family / instance | `team-building` / seed 0 |
| Oracle | `none` — No reference solution yet: the SAPAI Gym exam suite was exercised with real sapai/sapai-gym runs and calibrated; see the benchmark README. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Build a legal five-pet team and win one battle against the frozen seeded random opponent lineup before the 100-action budget is exhausted.

## Difficulty
Easy SAPAI Gym exam: build a legal five-pet team and win one battle against the frozen random opponent within 100 actions.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated. The frozen `initial_state_sha256` is calibrated from a real sapai/sapai-gym run (see the benchmark README).

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded runs reach the required validators (`runs_won >= runs_required_success`, `wins >= target_wins`, and `losses <= max_losses` when a loss limit is set); `runs_played` equals `runs_total`, `native_steps` equals the accepted action count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the live state; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
