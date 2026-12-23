# mazebench-connected-world-i01-standard

| | |
|---|---|
| Benchmark | MazeBench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: only live standard play is evaluated) |
| Simulator / robot | `mazebench` / `player` |
| Family / instance | `connected-world` / seed 0 |
| Oracle | `partial` — The public-command reference collects one gem across two rooms. It is a partial control. |
| Agent time budget | 43200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3` |

## Task
Collect 100 distinct gems across the connected MazeBench world using the native ASCII view.

## Difficulty
One connected world. Recover from deaths and navigate across room boundaries without an episode reset.

## Reference solution
The public-command reference collects one gem across two rooms. It is a partial control.

## Verification
Primary score is the native gem count. The verifier checks permanent credits, moves, refused commands and termination.

### Notes
The native environment and scoring rules are documented in [the benchmark README](../../../benchmarks/mazebench/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
