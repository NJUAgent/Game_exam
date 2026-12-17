# footsies-three-opponents-i03-standard

| | |
|---|---|
| Benchmark | FootsiesGym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: FootsiesGym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `footsies` / `game-agent` |
| Family / instance | `three-opponents` / seed 2 |
| Oracle | `none` — No reference solution yet: the FootsiesGym multi-game stack was exercised with real footsies-gym 1.2.0 runs and calibrated; see the benchmark README. |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win all three consecutive duels: each 4000-step game must end with seat p1 reward higher than seat p2 before its budget is exhausted.

## Difficulty
Hard FootsiesGym exam: three consecutive games against distinct undisclosed opponent styles (attacking, defensive and bait/counter); all three must be won.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated. The frozen `initial_state_sha256` is calibrated from a real footsies-gym run (see the benchmark README).

## Verification
The exam runs 3 consecutive games in one episode (3 wins required); each game has the 4000-step budget. The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded per-game results reach the required wins (3 of 3), each counted win requires the native round to end with seat p1's reward higher than seat p2's, `phases_played` equals `phases_total`, `phases_won`/`phases_terminated` are consistent, `native_steps` equals the accepted step count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the live state; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
