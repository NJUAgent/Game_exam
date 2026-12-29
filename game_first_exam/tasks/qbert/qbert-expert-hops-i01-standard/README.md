# qbert-expert-hops-i01-standard

| | |
|---|---|
| Benchmark | Q*bert |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Q*bert has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `qbert` / `game-agent` |
| Family / instance | `expert-hops` / seed 17 |
| Oracle | `full` — Frozen 355-action replay scoring 3800.0 native points. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Read a later board with intermediate cube colors and survive enemy encounters.

## Difficulty
Target 3800 native points at ALE mode 0, difficulty 1, from a start after 625 recorded inputs. All tasks have the same action and wall-clock budgets.

## Reference solution
The frozen oracle scores 3800.0 native points in 355 actions.

## Verification
The isolated verifier checks each recorded return and takes the best eligible normalized score (0–100) across up to three submissions. See the [Q*bert benchmark](../../../benchmarks/qbert/README.md).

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
