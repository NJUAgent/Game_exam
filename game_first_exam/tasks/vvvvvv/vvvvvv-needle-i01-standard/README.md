# vvvvvv-needle-i01-standard

| | |
|---|---|
| Benchmark | VVVVVV |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: VVVVVV has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `vvvvvv` / `game-agent` |
| Family / instance | `needle` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Climb and descend five narrow shafts in turn. Time the crossing of 14 horizontal patrols and reach the upper-right trinket. Cross the nine gates in order and collect the trinket. Each gate earns 0.1 once. The trinket earns the final 0.1 only after all nine gates. Dying or collecting a trinket ends play. On death or budget exhaustion you keep earned credit.

## Difficulty
Up to 150 decisions. The reference route needs 95.

## Reference solution
The oracle uses the public client. The isolated verifier checks the result against native metrics.

## Verification
Run the Harbor check linked from the benchmark README.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
