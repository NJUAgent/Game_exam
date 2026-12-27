# meowtank-bot-i01-standard

| | |
|---|---|
| Benchmark | Tank Battle |
| Mode | standard (`game-submission/1.0`) |
| Twin | — (none: Tank Battle has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `meowtank` / `game-agent` |
| Family / instance | `bot-development` / seed 8 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.13-slim-trixie@sha256:d764629ce0ddd8c71fd371e9901efb324a95789d2315a47db7e4d27e78f1b0e9` |

## Task
Develop one C++20 entry for a two-player Tank Battle series.

## Difficulty
Simultaneous moves, destructible terrain and CPU budgets.

## Reference solution
The oracle exercises isolated practice and submits the public starter.

## Verification
A separate offline verifier checks one source file. The host pairs verified entries for official play.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 4 GiB |
| `sim` | 1 | 1 GiB | 64 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 4 GiB |

- GPU: not needed.

## Details

### Notes
The instance seed is for practice only. See the benchmark README for paired scoring.
