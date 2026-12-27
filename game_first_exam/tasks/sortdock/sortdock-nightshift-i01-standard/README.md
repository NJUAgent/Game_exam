# sortdock-nightshift-i01-standard

| | |
|---|---|
| Benchmark | Backorder Storehouse |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Backorder Storehouse has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sortdock` / `game-agent` |
| Family / instance | `nightshift` / seed 460 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Complete all 36 orders in sequence on level 9 with a final score of at least 720.

## Difficulty
Navigate the warehouse, read the parcel labels and choose the correct loading dock. The game allows 120 seconds, equivalent to 1,875 actions of 64 ms each.

## Reference solution
The reference uses the public client to replay mouse drags and clicks. [Input sequence](solution/route.json)

## Verification
The verifier checks the native delivery count, dock penalties, end condition and remaining time. The task scores 1 for a completed queue that meets the minimum score. All other results earn 0.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
