# gamedojo-lumen-moth-i01-standard

| | |
|---|---|
| Benchmark | GameDojo |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GameDojo has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `gamedojo` / `game-agent` |
| Family / instance | `hollowknight` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Defeat the Four-Winged Sword Wielder boss in the GameDojo Hollow Knight fan remake from raw 854x480 RGB frames, using compact text actions.

- **Task**: defeat the boss before the native 300 s budget runs out; no resets.
- **Difficulty** is normal (0.5) at seed 0.
- **Observation** is the native RGB frame.
- **Action mode** is `compact`. Each action advances up to 200 ms.
- **Scoring** uses the fraction of boss HP removed. The native win flag is reported separately.

## Difficulty
This scenario uses the normal tier at seed 0. The reference clears it in 370 decisions.

## Reference solution
The upstream scripted controller generated the reference actions offline. The solution replays those actions using the public client.

## Verification
See [the metric checks](../../../benchmarks/gamedojo/metric_rules.py) and [the common grader](../../../runtime/grade.py).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
