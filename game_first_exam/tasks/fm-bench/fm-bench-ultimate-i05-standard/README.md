# fm-bench-ultimate-i05-standard

| | |
|---|---|
| Benchmark | FM-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: only live standard play is evaluated) |
| Simulator / robot | `fm_bench` / `manager` |
| Family / instance | `ultimate` / seed 42 |
| Oracle | `full` — Replay of oracle_v4 for ultimate, seed 42. Expected S_final 104.7548 and normalized reward 1.0. |
| Agent time budget | 43200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Compete for 20 seasons against 15 hard rivals under tight information and survival constraints.

## Difficulty
All 15 rivals use the hard policy. You get eight queries and four transfer negotiations per stop. The first firing or administration ends the run.

## Reference solution
The recorded oracle_v4 policy uses 5,662 public calls at 415 stops. The replay verifies the stop ID, each response and the live settlement of 104.7548. A score of 104.75 earns 100 points.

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
