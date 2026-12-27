# rocketleague-limited-boost-i01-standard

| | |
|---|---|
| Benchmark | Rocket League 2D |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GameWorld Rocket League 2D has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `rocketleague` / `game-agent` |
| Family / instance | `limited-boost` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play one continuous match against the native opponent for up to 132 actions.

## Difficulty
Drive the left car into the ball to score at the right goal. Defend the left goal. The match uses seed 42 throughout. Play continues on the same page after every goal. The native game handles the goal animation and restarts play with the current score. Actions during that animation count against the budget. Boost has no exam quota.

At the action limit, your score is goals for / max(1, goals for + goals against). A 2–1 win earns 2/3, a 1–2 loss earns 1/3 and a 1–1 draw earns 1/2. A scoreless match earns 0. The simulator records +1 for each goal for and −1 for each goal against. Success requires finishing ahead. A submission that ends before the action limit earns 0 even if you are leading. The four tasks have equal weight.

## Reference solution
The oracle submits legal actions through GameClient on the live simulator.

## Verification
The isolated verifier checks the simulator metrics and recomputes the primary score.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
