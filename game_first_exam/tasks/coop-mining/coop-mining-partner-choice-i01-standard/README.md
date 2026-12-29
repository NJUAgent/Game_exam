# coop-mining-partner-choice-i01-standard

| | |
|---|---|
| Benchmark | Coop Mining |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Coop Mining evaluates decisions with local observations) |
| Simulator / robot | `coop-mining` / `game-agent` |
| Family / instance | `partner-choice` / seed 3 |
| Oracle | `full` — Frozen replay scoring 433 native points in 1000 actions. |
| Agent time budget | 3600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.9.25-slim-bookworm@sha256:03dee9ce00747bb5390e7b4ad00307b4dbc7790f7da77cc3581f93cfa99a6363` |

## Task
Four miners pursue iron. Find the miner who can help you extract gold.

## Difficulty
Native scenario `coop_mining_5` with seed 3. All tasks share the same 1,000-action budget. A reference run earned 433 native points.

## Reference solution
The frozen reference reaches 433 points in 1000 actions.

## Verification
The isolated verifier checks points against the native extraction counts. See the [Coop Mining benchmark](../../../benchmarks/coop-mining/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 3 GiB | 192 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
