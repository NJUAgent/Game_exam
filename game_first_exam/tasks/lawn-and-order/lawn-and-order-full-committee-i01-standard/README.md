# lawn-and-order-full-committee-i01-standard

| | |
|---|---|
| Benchmark | Lawn and Order |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: the task uses a live, hidden-information match) |
| Simulator / robot | `lawn-and-order` / `game-agent` |
| Family / instance | `full-committee` / seed 45 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/maven:3.9.6-eclipse-temurin-21@sha256:8d63d4c1902cb12d9e79a70671b18ebe26358cb592561af33ca1808f00d935cb` |

## Task
Build matching sets in a full six-home neighborhood. Control seat 2 in a 6-player TAG match.

## Difficulty
Each other seat uses TAG information-set MCTS with 768 iterations per choice.

## Reference solution
The oracle replays 50 actions through the public client.

## Verification
The isolated verifier checks the scored seat's native result. See the [benchmark README](../../../benchmarks/lawn-and-order/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
