# sushi-go-full-table-i01-standard

| | |
|---|---|
| Benchmark | Sushi Go! |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: the task uses a live, hidden-information match) |
| Simulator / robot | `sushi-go` / `game-agent` |
| Family / instance | `full-table` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/maven:3.9.6-eclipse-temurin-21@sha256:8d63d4c1902cb12d9e79a70671b18ebe26358cb592561af33ca1808f00d935cb` |

## Task
Draft at a full five-seat table with less chance of seeing the same cards again. Control seat 2 in a 5-player TAG match.

## Difficulty
Each other seat uses TAG information-set MCTS with 768 iterations per choice.

## Reference solution
The oracle replays 18 actions through the public client.

## Verification
The isolated verifier checks the scored seat's native result. See the [benchmark README](../../../benchmarks/sushi-go/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
