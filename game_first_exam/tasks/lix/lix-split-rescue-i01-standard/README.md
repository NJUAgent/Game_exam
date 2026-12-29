# lix-split-rescue-i01-standard

| | |
|---|---|
| Benchmark | Lix |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: graded through the isolated live simulator, PROTOCOL §2) |
| Simulator / robot | `lix` / `game-agent` |
| Family / instance | `split-rescue` / seed 0 |
| Oracle | `full` — Lix 0.10.36 verified 12/12 rescued at tick 766 using 4 skills and 54 client commands. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |

## Task
Guide all twelve lix from two hatches to the common exit. Lix walk on their own. The hatches feed separate routes and both groups use the same skill inventory. Rescue at least 12 of 12 lix in a single episode.

## Difficulty
Two groups approach different hazards from opposite directions and at different heights. The shared skill stock must cover both routes, and no losses are allowed.

## Reference solution
Lix 0.10.36 verified 12/12 rescued at tick 766 using 4 skills and 54 client commands.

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
