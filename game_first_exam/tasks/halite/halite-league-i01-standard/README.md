# halite-league-i01-standard

| | |
|---|---|
| Benchmark | Halite |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Halite has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `halite` / `game-agent` |
| Family / instance | `league` / seed 101 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play 12 matches on four boards against three tiers of mining opponents. One episode has up to 1440 decisions. See [the frozen schedule](../README.md).

Each completed match awards 20 points for an outright win by native reward and up to 80 points for deposits. A tie or loss earns no win bonus. All players earn performance points equal to 80 times the ratio of net deposits to the target increase, clipped to [0, 1] before multiplication. Subtract the opening 5,000 from both your bank and the target. Cargo at sea earns nothing. Unfinished and unplayed matches earn zero. Average all 12 matches and divide by 100 for the normalized score.

## Difficulty
The agent must maintain one controller across three opponent tiers on each of four fixed openings using the public client.

## Reference solution
The solution runs through the public client and plays the entire schedule.

## Verification
The verifier recomputes the score from the trusted game service's match ledger.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
