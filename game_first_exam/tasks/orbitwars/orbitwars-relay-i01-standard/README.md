# orbitwars-relay-i01-standard

| | |
|---|---|
| Benchmark | Orbit Wars |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Orbit Wars has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `orbitwars` / `game-agent` |
| Family / instance | `relay` / seed 14 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Finish first and meet all 3 control windows during this 90-turn match.

## Difficulty
Hold a series of rotating planets and increase their combined production.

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
- Turns 35 to 44 — hold=[12, 16, 18], production=15
- Turns 45 to 59 — hold=[12, 14, 16, 17, 18, 19], production=30
- Turns 60 to 90 — hold=[12, 13, 14, 15, 16, 17, 18, 19], territory=16
