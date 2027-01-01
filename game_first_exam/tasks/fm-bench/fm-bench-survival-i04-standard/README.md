# fm-bench-survival-i04-standard

| | |
|---|---|
| Benchmark | FM-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: only live standard play is evaluated) |
| Simulator / robot | `fm_bench` / `manager` |
| Family / instance | `survival` / seed 7 |
| Oracle | `full` — Replay of oracle_v4 for survival, seed 7. Expected S_final 105.0938 and normalized reward 1.0. |
| Agent time budget | 43200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Keep your club solvent and satisfy a stricter board for 20 seasons without revival.

## Difficulty
The board has less patience and sets stricter targets. The first firing or administration ends the run.

## Reference solution
The recorded oracle_v4 policy uses 5,214 public calls at 399 stops. The replay verifies the stop ID, each response and the live settlement of 105.0938. A score of 105.09 earns 100 points.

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
