# katomic-campaign-i01-standard

| | |
|---|---|
| Benchmark | KAtomic Campaign |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: KAtomic Campaign has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `katomic-campaign` / `game-agent` |
| Family / instance | `campaign` / seed 0 |
| Oracle | `partial` — Clears Water twice and Prussic Acid once, verifies two distinct clears and auto-advance. |
| Agent time budget | 3600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play the original 83 levels in a single timed run. See the [campaign rules and leaderboard](../../../benchmarks/katomic-campaign/README.md).

## Difficulty
Balance search time, code reuse and level selection under one shared deadline.

## Reference solution
The partial oracle checks first clears, replay deduplication, skipping, selection and restarts on two levels.

## Verification
The offline verifier checks distinct native first clears and command timestamps. The leaderboard applies the Harbor execution cutoff to clears and command counts.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
