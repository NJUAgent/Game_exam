# fm-bench-solo-20y-i01-standard

| | |
|---|---|
| Benchmark | FM-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: only live standard play is evaluated) |
| Simulator / robot | `fm_bench` / `manager` |
| Family / instance | `solo-20y` / seed 1 |
| Oracle | `full` — Upstream Harbor oracle_v4 action replay for seed 1. Expected S_final 108.5141 and normalized reward 1.0. |
| Agent time budget | 43200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Manage a football club over 20 seasons using the public FM-Bench Solo tools.

## Difficulty
Control a club under hidden ability, budget and time constraints over hundreds of decision stops.

## Reference solution
The upstream Harbor solution replays the seed-1 oracle_v4 recording using the same public tools as the agent. Each command must succeed at the recorded stop. The final live score must equal the upstream reference.

## Verification
The verifier checks the native composite, discounts, settlement status and reference reward. Completion and raw score are separate.

### Notes
The native environment and scoring rules are documented in [the benchmark README](../../../benchmarks/fm_bench/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
