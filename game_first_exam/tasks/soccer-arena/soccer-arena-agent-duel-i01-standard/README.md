# soccer-arena-agent-duel-i01-standard

| | |
|---|---|
| Benchmark | Soccer Arena |
| Mode | standard (`soccer-arena-program/1.0`) |
| Twin | — (none: sealed program submission is the only mode) |
| Simulator / robot | `soccer-arena` / `game-agent` |
| Family / instance | `agent-duel` / seed 7003 |
| Oracle | `partial` — The supplied fixed opponent verifies a valid submission and full native matches. A positive xG margin is not guaranteed. |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.23.4-bookworm-slim@sha256:5ec23b7c622b00547753bc6ffd78085dd868a68aeb41c8e0a1418f033e13d96d` |

## Task
Develop a JavaScript brain in a 1,800-second coding session. Practice against the supplied opponent, a second script or the same script. The verifier seals your entry for matches against the other agent’s independent submission.

## Difficulty
Design and test a controller for an eleven-player team.

## Reference solution
The oracle submits a legal baseline controller to exercise collection and the formal match path. It does not guarantee a win.

## Verification
The offline verifier collects each brain. The independent referee checks the sealed pair, both teams’ orders and the replay. Average the team’s xG difference over two home and two away matches per seed, then over seven seeds. Only a complete 28-match schedule is rankable.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
