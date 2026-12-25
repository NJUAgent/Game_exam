# spacechem-bonding-5-i01-standard

| | |
|---|---|
| Benchmark | SpaceChem |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: SpaceChem has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `spacechem` / `game-agent` |
| Family / instance | `bonding_5` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
bonding_5 · production · easy · 600 s. See the [benchmark protocol](../../../benchmarks/spacechem/README.md).

## Difficulty
Easy · 10 minutes. Route pipes on a production map with at most 3 reactors. Output targets in simulator order: 40, 40.

## Reference solution
Oracle exports (MIT)

- Wincon (GPT-6 Astra), bonding_5.1004-3-78.txt
- Wincon (GPT-6 Astra), bonding_5.1121-3-76.txt

## Verification
The isolated verifier rebuilds every retained CE design, checks random inputs and recomputes all scores.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
