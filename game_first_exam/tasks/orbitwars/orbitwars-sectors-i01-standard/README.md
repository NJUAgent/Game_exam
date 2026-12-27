# orbitwars-sectors-i01-standard

| | |
|---|---|
| Benchmark | Orbit Wars |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Orbit Wars has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `orbitwars` / `game-agent` |
| Family / instance | `sectors` / seed 33 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Finish first and meet all 4 control windows during this 100-turn match.

## Difficulty
Expand into all four quadrants and maintain control as planets rotate.

You are seat 0. Finish first outright against all three native starter bots and satisfy every line below. First place uses all your ships on planets and in flight. Meeting both conditions scores 1. Any missed condition scores 0.

The requirements apply after **every turn** of each inclusive interval, including its first and last turns. All numbers are minimums except the turn numbers and planet IDs. If the match ends early, the terminal state is used for all remaining checks.

- hold lists the planet IDs you must own continuously.
- territory counts your non-comet planets. quadrant requires at least that many of your non-comet planets in **each** of the four quadrants after their movement. Divide the map at x=50 and y=50, with boundary points assigned to the x>=50 and y>=50 halves respectively.
- production is the sum of production on your rotating non-comet planets. reserve counts only the ships stationed on those planets. A planet rotates when its distance from (50,50) plus radius is strictly below 50.
- ships counts all of your ships, including those on comets and in flight.

Read game.spec()["campaign"] for the same machine-readable intervals. The campaign_progress observation is a list in the same order. Each entry is null until checked and then shows the minimums reached so far, with hold giving the continuously owned required IDs.

## Reference solution
The oracle uses the public client. The isolated verifier checks the result against native metrics.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details

### Required control windows
- Turns 35 to 59 — territory=8, hold=[12, 14, 26]
- Turns 60 to 74 — territory=16, quadrant=2, production=30
- Turns 75 to 89 — territory=22, quadrant=5, production=35
- Turns 90 to 100 — territory=28, quadrant=6, ships=1300
