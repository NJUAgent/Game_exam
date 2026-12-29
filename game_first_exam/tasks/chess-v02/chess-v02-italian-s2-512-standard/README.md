# chess-v02-italian-s2-512-standard

| | |
|---|---|
| Benchmark | Chess v0.2 |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Chess v0.2 has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `chess-v02` / `game-agent` |
| Family / instance | `research-s2-512` / seed 88134005 |
| Oracle | `none` — Research component replays are external to agent tasks. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Development candidate. See [the Chess v0.2 exam catalogue](../README.md).

## Difficulty
The fixed opponent is Stockfish 17.1 with a request budget of 512 nodes per move.

## Reference solution
This fixture has no bundled reference solution.

## Verification
The isolated verifier starts at `tests/test.sh` and runs the pinned shared grader.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
