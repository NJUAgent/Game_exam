# minimetro-delta-i02-standard

| | |
|---|---|
| Benchmark | Mini Metro |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Mini Metro has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `minimetro` / `game-agent` |
| Family / instance | `delta` / seed 1 |
| Oracle | `partial` — Offline demonstration replayed through GameClient reaches first delivery (solution/actions.json). No optimality claim. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Maximize passenger deliveries on Delta v1 using fast RGB observations and native mouse and keyboard events. One episode, up to 36,000 decisions. Four tunnels across the two rivers.

## Difficulty
Locate small stations, connect destinations and allocate rolling stock before passengers time out. This map uses seed 1 from a fixed ten-seed panel.

## Reference solution
The upstream demonstrator used privileged coordinates offline. Replay the frozen inputs through GameClient, then wait until game over. Expect 19 deliveries in 1080 decisions. This checks transport and scoring only.

## Verification
The separate verifier checks sealed live evidence and native delivery totals. One delivery is the auxiliary success flag. Count early exits separately when ranking.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 2 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details
| | |
|---|---|
| Key | Value |

### Notes
PlayerPixelEnv at upstream revision 09ff4df952f41fffafee60363fab9d6e8ca9c6a5. The engine and reference actions are excluded from the agent image.
