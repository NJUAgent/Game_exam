# fm-bench-limited-intel-i03-standard

| | |
|---|---|
| Benchmark | FM-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: only live standard play is evaluated) |
| Simulator / robot | `fm_bench` / `manager` |
| Family / instance | `limited-intel` / seed 2026 |
| Oracle | `full` — Replay of oracle_v4 for limited-intel, seed 2026. Expected S_final 101.6787 and normalized reward 1.0. |
| Agent time budget | 43200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Manage a club for 20 seasons with eight queries and four transfer negotiations per stop.

## Difficulty
Use at most eight queries and four transfer negotiations per stop. Decide which scouting reports are worth a query.

## Reference solution
The recorded oracle_v4 policy uses 5,134 public calls at 394 stops. The replay verifies the stop ID, each response and the live settlement of 101.6787. A score of 101.67 earns 100 points.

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
