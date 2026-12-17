# ygoenv-rl-three-decks-i04-standard

| | |
|---|---|
| Benchmark | YGOEnv |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: YGOEnv has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `ygoenv` / `game-agent` |
| Family / instance | `rl-three-decks` / seed 3 |
| Oracle | `none` — No reference solution yet: the YGOEnv multi-duel exam suite was exercised with real pinned ygoenv + ygoai release-checkpoint runs and calibrated; see the benchmark README. |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play three consecutive duels (one 2000-decision game each) against the frozen pretrained RL opponent; each duel gives you a different hidden deck with a different mechanism, and you must win at least one duel with every deck.

## Difficulty
Expert YGOEnv exam: one program must pilot three different hidden decks against the frozen pretrained RL policy, with a 2000-decision budget per duel.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated. The frozen `initial_state_sha256` is calibrated from real ygoenv/ygoai runs (see the benchmark README).

## Verification
The episode runs 3 consecutive duels with 2000 decisions each; it succeeds only when at least 3 duels are won (a budget timeout in a duel is not a win); the hidden duel seeds/decks are frozen in the instance. The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded duel results reach the required wins (`duels_won >= duels_required` with `duels_played == duels_total`); a counted win requires the native duel to end with the agent seat winning; `native_steps` equals the accepted decision count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the live state; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
