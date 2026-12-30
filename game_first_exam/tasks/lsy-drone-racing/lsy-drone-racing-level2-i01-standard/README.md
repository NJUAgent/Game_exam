# lsy-drone-racing-level2-i01-standard

| | |
|---|---|
| Benchmark | LSY Drone Racing |
| Mode | standard (`lsy-drone-racing-program/1.0`) |
| Twin | — (none: LSY Drone Racing has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `lsy_drone_racing` / `game-agent` |
| Family / instance | `level2` / seed 1337 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4` |

## Task
Develop a controller in Level 0 practice and qualify in 20 simulated Level 2 races.

## Difficulty
Develop on Level 0 with noisy actions and dynamics. Level 2 adds unknown per-race vehicle and course perturbations. Four gates require five directed crossings.

## Reference solution
The reference entry in `solution/controller.py` uses only public observations. The solve script also checks a custom Level 0 practice map.

## Verification
Set a private 32-byte hex LSY_PANEL_KEY on the host before starting Harbor. The public seed 1337 is for practice checks only. The independent verifier loads one frozen entry in 20 fresh workers. At least 10 finishes qualify. Rank qualifiers by mean successful simulated time, using total_ticks / (50 × finishes). Compare only events with matching panel and instance digests. See verifier/event.json for evidence and verifier/metrics.json for the completion rate.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 4 | 4 GiB | 256 | no GPU | 4 GiB |
| `sim` | 4 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 4 | 4 GiB | no cap | no GPU | 4 GiB |

- GPU: not needed.
