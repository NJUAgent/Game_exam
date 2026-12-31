# sapai-arena-10wins-i03-standard

| | |
|---|---|
| Benchmark | SAPAI Gym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: SAPAI Gym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sapai` / `game-agent` |
| Family / instance | `arena-10wins` / seed 2 |
| Oracle | `partial` — Deterministic GameClient baseline exercises the complete episode without privileged inputs. A win is not guaranteed. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Reach at least ten wins with at most two battle losses within 1000 actions.

## Difficulty
Hard SAPAI Gym exam: a ten-win arena run against the frozen strongest native opponent pool within 1000 actions, with an extra validator requiring at most two battle losses.

## Reference solution
A deterministic partial baseline in `solution/solve.sh` uses the public client and plays until the episode ends. It has no access to the frozen instance.

## Verification
The episode succeeds only when the 10-win target is reached with at most 2 battle losses (losses are validated separately from the native terminated flag). The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the recorded runs reach the required validators (`runs_won >= runs_required_success`, `wins >= target_wins`, and `losses <= max_losses` when a loss limit is set); `runs_played` equals `runs_total`, `native_steps` equals the accepted action count, and `native_max_steps` equals the frozen total budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the live state; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
