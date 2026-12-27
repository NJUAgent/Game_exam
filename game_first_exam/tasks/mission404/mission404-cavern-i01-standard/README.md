# mission404-cavern-i01-standard

| | |
|---|---|
| Benchmark | 404 Mission |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: 404 Mission has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `mission404` / `game-agent` |
| Family / instance | `cavern` / seed 747 |
| Oracle | `full` |
| Agent time budget | 100 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Recover 4 underwater cards in one dive without hitting a mine or running out of oxygen.

## Difficulty
You have 110 decisions.

## Reference solution
The reference replays 80 public commands.

## Verification
Recovering cards earns half the score in equal shares. Completing the mission earns the remaining half. Progress survives a loss or budget limit. You have one attempt.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
