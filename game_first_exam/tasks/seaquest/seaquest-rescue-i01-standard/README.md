# seaquest-rescue-i01-standard

| | |
|---|---|
| Benchmark | Seaquest |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Seaquest has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `seaquest` / `game-agent` |
| Family / instance | `rescue` / seed 13 |
| Oracle | `full` — Frozen 1316-action replay scoring 1200.0 native points. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Start deep with low oxygen and a diver aboard. Surface and refill before losing a submarine, then continue scoring.

## Difficulty
Target 1200 native points at ALE mode 0, difficulty 0, from a start after 435 recorded inputs. All tasks have the same action and wall-clock budgets.

## Reference solution
The frozen oracle scores 1200.0 native points in 1316 actions.

## Verification
The isolated verifier checks each recorded return and takes the best eligible normalized score (0–100) across up to three submissions. See the [Seaquest benchmark](../../../benchmarks/seaquest/README.md).

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| `worker1` | 1 | 1 GiB | 64 | no GPU | — |
| `worker2` | 1 | 1 GiB | 64 | no GPU | — |
| `worker3` | 1 | 1 GiB | 64 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
