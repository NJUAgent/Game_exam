# seaquest-expert-dive-i01-standard

| | |
|---|---|
| Benchmark | Seaquest |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Seaquest has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `seaquest` / `game-agent` |
| Family / instance | `expert-dive` / seed 17 |
| Oracle | `full` — Frozen 944-action replay scoring 1100.0 native points. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Start in later waters with a nearly empty oxygen gauge. Reach the surface and refill before losing a submarine, then continue scoring.

## Difficulty
Target 1100 native points at ALE mode 0, difficulty 1, from a start after 985 recorded inputs. All tasks have the same action and wall-clock budgets.

## Reference solution
The frozen oracle scores 1100.0 native points in 944 actions.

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
