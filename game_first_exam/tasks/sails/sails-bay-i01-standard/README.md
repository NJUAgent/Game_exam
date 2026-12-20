# sails-bay-i01-standard

| | |
|---|---|
| Benchmark | Sails |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Sails has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sails` / `game-agent` |
| Family / instance | `bay` / seed 42 |
| Oracle | `full` |
| Agent time budget | 105 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Complete these sales in order. Each step window and cash range is inclusive. Count decisions from 1, including travel. The entire hold must match immediately before the sale. Sell the named good using its -99 order. The cash check comes immediately after that sale. Other trades are allowed. A sale only counts toward the next open contract. Missing its deadline ends the voyage. The observation shows delivery_steps for completed sales and due for the next deadline. 1. Steps 2-9, port 1. Sell 3 Spices from a hold of 3 Spices, 47 Wheat. Cash after sale 5783-6483. Visit at least 5 distinct ports overall. After the contracts, finish at port 3 with 5473-5823 cash and exactly 10 Cotton.

## Difficulty
The decision budget is 13.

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
