# ygoenv-rl-challenge-i03-standard

| | |
|---|---|
| Benchmark | YGOEnv |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: YGOEnv has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `ygoenv` / `game-agent` |
| Family / instance | `rl-challenge` / seed 2 |
| Oracle | `none` — No reference solution yet: the YGOEnv stack (blue-eyes, mirror-match, rl-challenge) was exercised locally with the pinned ygoenv + ygoai release checkpoint; see the benchmark README. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win a Yu-Gi-Oh! duel with the frozen Blue-Eyes deck against the frozen pretrained RL opponent on seat 1. The duel ends on the native win/loss signal.

## Difficulty
Third YGOEnv exam: a 2000-decision budget against the upstream pretrained RL agent (ygoai RNNAgent, release checkpoint 0546_22750M.flax_model) driving seat 1 in self-play mode.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated. The recorded demo uses a seeded random legal-option agent and loses to the pretrained opponent. See the benchmark README for the calibration status of the initial-state pin.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the native duel ended with the agent seat (`winner = 0`), `native_steps` equals the accepted decision count, `native_max_steps` equals the frozen decision budget, and a truncation requires the native decision budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the live state; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
