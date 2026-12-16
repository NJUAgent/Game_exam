# ygoenv-rl-challenge-i03-standard

| | |
|---|---|
| Benchmark | YGOEnv |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: YGOEnv has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `ygoenv` / `game-agent` |
| Family / instance | `rl-challenge` / seed 2 |
| Oracle | `none` — No reference solution yet: the YGOEnv build (ygopro extension and card database) must be calibrated first; the pretrained RL-challenge opponent checkpoint is not shipped (fail closed; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win a Yu-Gi-Oh! duel with the frozen Blue-Eyes deck against the frozen pretrained RL opponent on seat 1. The duel ends on the native win/loss signal.

## Difficulty
Third YGOEnv exam: a 2000-decision budget against a pretrained RL opponent; the opponent inference path and checkpoint are not shipped yet (fail closed until provided).

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated; the pretrained opponent inference path is a TODO (fail closed; see the benchmark README). The frozen `initial_state_sha256` is a calibration placeholder until a real ygoenv build is calibrated (see the benchmark README).

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the native duel ended with seat 0 as the winner, `native_steps` equals the accepted decision count, `native_max_steps` equals the frozen decision budget, and a truncation requires the native decision budget. It does not replay the trajectory.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
