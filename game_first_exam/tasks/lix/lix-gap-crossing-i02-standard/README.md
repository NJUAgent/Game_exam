# lix-gap-crossing-i02-standard

| | |
|---|---|
| Benchmark | Lix |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: graded through the isolated live simulator, PROTOCOL §2) |
| Simulator / robot | `lix` / `game-agent` |
| Family / instance | `gap-crossing` / seed 0 |
| Oracle | `full` — Lix 0.10.36 verified 7 of 8 lix rescued at tick 827 using 2 skills and 55 client commands. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |

## Task
Guide at least seven of eight lix through two gaps to the exit. Lix walk on their own. Assign skills to individuals to change the route before the group reaches each gap.

## Difficulty
Two gaps require separate terrain additions. The long spawn interval leaves time to manage each crossing. The native goal allows one loss.

## Reference solution
Lix 0.10.36 verified 7 of 8 lix rescued at tick 827 using 2 skills and 55 client commands.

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
