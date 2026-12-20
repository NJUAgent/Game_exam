# sortdock-nightshift-i01-standard

| | |
|---|---|
| Benchmark | Backorder Storehouse |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Backorder Storehouse has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `sortdock` / `game-agent` |
| Family / instance | `nightshift` / seed 42 |
| Oracle | `full` |
| Agent time budget | 33 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Adapter survey and scheduling variant, level 9. Inspect all racks and return to rack 0. Deliver all 36 parcels for 720 points. Meet all time windows and change racks at most 24 times during dispatch. Respect dock spacing. No three consecutive deliveries may come from the same rack. Follow the dock cleanup rules. Avoid dock closures.

## Difficulty
The decision budget is 120.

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
