# witnessbench-series-fv01-tw13-fv04-i01-standard

| | |
|---|---|
| Benchmark | WitnessBench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: WitnessBench has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `witnessbench` / `game-agent` |
| Family / instance | `fv` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Complete all 15 levels across fv01 → tw13 → fv04. Each set has a different hidden rule. The observation is the standard text board with an additional header tracking the set, completed levels and remaining actions. The six native actions and the 300-step per-level cap remain in force.

## Difficulty
Expert series. The 257-action shared budget includes confirmation, reset and blocked moves. The primary score is the fraction of solved levels.

## Reference solution
The 205 reference actions concatenate the existing offline solutions in order. Execute via the public game client.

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
