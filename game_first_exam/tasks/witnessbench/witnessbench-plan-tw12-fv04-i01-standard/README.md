# witnessbench-plan-tw12-fv04-i01-standard

| | |
|---|---|
| Benchmark | WitnessBench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: WitnessBench has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `witnessbench` / `game-agent` |
| Family / instance | `tw` / seed 0 |
| Oracle | `full` |
| Agent time budget | 135 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Complete five new tw12 levels and then five new fv04 levels. The current text board exposes every clue. The instructions specify both rules. Each successful confirmation advances the native engine. Each of ten levels earns 0.1 independently. Skip or exhaust one board to move to the next.

## Difficulty
Advanced planning. The two sets combine region constraints with a change of rule. The action allowance is 300 per level and 3,000 overall. The 135-second session budget is shared across both sets.

## Reference solution
Replay the 361 reference actions in `solution/actions.json` with the public client. These paths prove feasibility. Other paths are accepted whenever the native checks pass.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
