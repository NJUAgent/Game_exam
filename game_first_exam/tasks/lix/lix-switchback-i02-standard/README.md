# lix-switchback-i02-standard

| | |
|---|---|
| Benchmark | Lix |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: graded through the isolated live simulator, PROTOCOL §2) |
| Simulator / robot | `lix` / `game-agent` |
| Family / instance | `switchback` / seed 0 |
| Oracle | `full` — Lix 0.10.36 verified 10/10 rescued at tick 950 using 4 skills and 66 client commands. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |

## Task
Guide all ten lix to the exit on the lower tier. Lix walk on their own. The upper and lower routes have different obstacles.

## Difficulty
A faster crowd must switch from the upper route to the lower route. Steel seals the upper route over the exit, and no losses are allowed.

## Reference solution
Lix 0.10.36 verified 10/10 rescued at tick 950 using 4 skills and 66 client commands.

## Verification
The isolated verifier checks the frozen instance and the simulator's native rescue counters. See the [benchmark README](../../../benchmarks/lix/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
