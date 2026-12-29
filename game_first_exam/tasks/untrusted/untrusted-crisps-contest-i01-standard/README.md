# untrusted-crisps-contest-i01-standard

| | |
|---|---|
| Benchmark | Untrusted |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Untrusted has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `untrusted` / `game-agent` |
| Family / instance | `crisps-contest` / seed 14 |
| Oracle | `full` |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.23.2-bookworm-slim@sha256:43aeff40f4afc22e83f7589a2f37e111cff5ca84529571f1c8415bcc5fcc21b2` |

## Task
Obtain the Algorithm and leave with your computer.

## Difficulty
Manage consumable keys while retaining the Algorithm and computer.

## Reference solution
`solution/solve.sh` submits `edits.json` once and then reads `moves.txt`.

## Verification
The offline verifier checks sealed command counts, milestones, death, JavaScript failure and native exit. See [Untrusted](../../../benchmarks/untrusted/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
