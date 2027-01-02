# factorio-logistics-science-pack-throughput-i01-standard

| | |
|---|---|
| Benchmark | Factorio |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this exam uses the live benchmark interface) |
| Simulator / robot | `factorio` / `game-agent` |
| Family / instance | `lab-play` / seed 0 |
| Oracle | `none` — Unassisted production is checked on the original and an empty replica. No solution is bundled. |
| Agent time budget | 3600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Automatically produce logistic science packs at 16 per game minute on both final factory tests.

## Difficulty
Medium. Automate both belts and inserters. Starting supplies do not carry over to the empty factory.

## Reference solution
No reference factory is provided for this task.

## Verification
The verifier checks the opening, ordered code hashes, native windows, game log and final dual-surface measurements. Scores combine peak output (10), intact production (20) and production after clearing stock (70). Coding and direct text agents each have 3,600 seconds, 64 accepted submissions and no reset. Direct text agents have at most 64 decisions. A program admitted before cutoff may finish under the original 120-second execution limit. The final production tests run after control ends.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 2 GiB | 256 | no GPU | 2 GiB |
| `engine` | 1.5 | 2 GiB | 256 | no GPU | — |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
