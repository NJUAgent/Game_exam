# pogema-small-i01-standard

| | |
|---|---|
| Benchmark | POGEMA |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: POGEMA has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pogema` / `grid-agent` |
| Family / instance | `small` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
4 roles navigate an 8×8 native grid with private local observations. The benchmark uses upstream priority collisions, disappearance on arrival and a 64-step horizon. The full oracle uses the same deployed local policy interface as an evaluated agent. This is a public calibration instance.

## Difficulty
Every role must plan from a radius-five window. A role disappears on first arrival. Crowding can block a selected move.

## Reference solution
The local search policy in `solution/policy.py` runs independently in every role. It uses only the three observation channels and private pseudorandom state.

## Verification
The standard grader in the separate verifier cross-checks the primary ISR, team CSR and upstream terminal ep_length against individual first-arrival steps.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| `policy` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
