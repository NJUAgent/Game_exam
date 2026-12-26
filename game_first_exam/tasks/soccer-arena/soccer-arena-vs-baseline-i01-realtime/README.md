# soccer-arena-vs-baseline-i01-realtime

| | |
|---|---|
| Benchmark | Soccer Arena |
| Mode | realtime (`soccer-arena-live/1.0`) |
| Twin | — (none: the match is hosted by an isolated realtime referee) |
| Simulator / robot | `soccer-arena` / `game-agent` |
| Family / instance | `vs-baseline` / seed 7003 |
| Oracle | `partial` — The reference agent submits a live update and follows the official match to full time. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.23.4-bookworm-slim@sha256:5ec23b7c622b00547753bc6ffd78085dd868a68aeb41c8e0a1418f033e13d96d` |

## Task
Coach the starting team in a live match against the fixed opponent. Use the shell and arena-live to inspect feedback and update a JavaScript brain during the 900-second coding session.

## Difficulty
Improve a football strategy while the native match clock is running.

## Reference solution
The Oracle exercises a live update and waits for full time.

## Verification
Each leg has a fresh Harbor session. The independent referee checks live updates, both teams’ orders and the replay. Average the team’s xG difference over two home and two away matches per seed, then over seven seeds. Only a complete 28-match schedule is rankable.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
