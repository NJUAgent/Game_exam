# sails-passage-i01-standard

| | |
|---|---|
| Benchmark | Sails |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Sails has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sails` / `game-agent` |
| Family / instance | `passage` / seed 49 |
| Oracle | `full` |
| Agent time budget | 360 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Open shops on at least 3 different islands. Complete at least 2 purchases and 2 sales. Hold at least 2800 cash.

## Difficulty
You have 220 decisions. Each one holds keys for a specified number of frames.

## Reference solution
The [route](solution/route.json) takes 127 decisions using the public client.

## Verification
The separate verifier checks the market receipts, encounter changes, cash, cargo, voyage progress and outcome in the sealed record.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
