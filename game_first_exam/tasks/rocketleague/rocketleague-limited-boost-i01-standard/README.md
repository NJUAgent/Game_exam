# rocketleague-limited-boost-i01-standard

| | |
|---|---|
| Benchmark | GameWorld Rocket League 2D |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GameWorld Rocket League 2D has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `rocketleague` / `game-agent` |
| Family / instance | `limited-boost` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play a three-kickoff match against the native opponent with 44 actions and 20 boost actions per kickoff.

## Difficulty
You control the car on the left. Score at the right goal and defend the left. Each kickoff ends at a goal or its action limit. A new kickoff starts automatically with a fresh boost allowance. When the allowance runs out, boost commands still drive or jump but no longer apply boost. Your match result is goals for divided by all goals, or 0 if neither side scores. A 2–1 win earns 2/3 and a 1–2 loss earns 1/3. Each unfinished kickoff counts as one goal against in the denominator. The four match results have equal weight.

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
