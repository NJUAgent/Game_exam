# backgammon-search-i07-standard

| | |
|---|---|
| Benchmark | Backgammon |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Backgammon has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `backgammon` / `game-agent` |
| Family / instance | `search` / seed 71 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play classic backgammon with fifteen checkers per side against the strongest frozen search opponent. Control seat 0 in one OpenSpiel game.

## Difficulty
Frozen match against a deterministic opponent at search setting 8.

## Reference solution
The oracle executes a frozen 42-action native win.

## Verification
The isolated verifier checks the trusted outcome. Game settings and evidence are documented in the [benchmark README](../../../benchmarks/backgammon/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
