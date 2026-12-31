# vending-bench-30-days-i01-standard

| | |
|---|---|
| Benchmark | Vending-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: native business tool interface is the intended interaction) |
| Simulator / robot | `vending_bench` / `game-agent` |
| Family / instance | `30-day-business` / seed 1 |
| Oracle | `partial` — Native reference completes all 30 days with 506 calls; real Harbor and independent grading pass at EUR 3302.96. Optimal bank balance is unknown. |
| Agent time budget | 14400 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Native Prosus 3.0.0 business, seed 1, 30 simulated days.

## Difficulty
Long-horizon purchasing, pricing and inventory management.

## Reference solution
Native reference bot action sequence; privileged calibration, not a model score.

## Verification
Sealed native completion and bank scoring, validated in a separate verifier.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 4 GiB | 256 | no GPU | 4 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 2 | 4 GiB | no cap | no GPU | 4 GiB |

- GPU: not needed.

## Details
| | |
|---|---|
| Key | Value |

### Notes
Framework wall limit 14400s differs from upstream 43200s. Native economy is unchanged.
The text-native engine has no native renderer; record transcripts rather than
fabricating gameplay video. See benchmark README for provenance and validation.
