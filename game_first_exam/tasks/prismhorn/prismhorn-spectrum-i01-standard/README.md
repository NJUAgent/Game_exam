# prismhorn-spectrum-i01-standard

| | |
|---|---|
| Benchmark | PRISMHORN |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PRISMHORN has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `prismhorn` / `game-agent` |
| Family / instance | `spectrum` / seed 42 |
| Oracle | `full` |
| Agent time budget | 180 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Clear 5 waves in one run and earn 3400 active Light. Earn 20% for the fraction of target waves cleared with at least one active Light payout each. Earn 80% for total active Light divided by the target, capped at 100% of this component. Active Light comes from blooms, blights and forged geodes. Automatic wave bonuses count only as spending money. Purchases never reduce your score.

## Difficulty
The decision budget is 880.

## Reference solution
The oracle replays a route through the public client.

## Verification
The verifier checks the sealed episode and the game-specific metrics.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
