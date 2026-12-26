# rts-arena-duel-i01-standard

| | |
|---|---|
| Benchmark | RTS Arena |
| Mode | standard (`rts-arena-program/1.0`) |
| Twin | — (none: RTS Arena has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `rtsarena` / `game-agent` |
| Family / instance | `duel` / seed 2026 |
| Oracle | `full` |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Run the rts-arena standard suite. One sealed controller plays four idle and eight style matches. Each win counts 1/12. See the benchmark README for replay and pairing.

## Difficulty
A single controller must manage delayed production and resource delivery, explore under fog of war and react to different opponents from either seat. Only development games can restart.

## Reference solution
The Oracle submits the bundled upstream boom controller via `solution/solve.sh`. It exercises the submission and grading path.

## Verification
The isolated `tests/test.sh` runs the benchmark grader on the sealed entry. Check `verifier/metrics.json` for the weighted win rate and `verifier/solo/event.json` for individual games. Open each game directory’s replay.html in a WebGL 2 browser for the native 3D replay. A missing submission has no match log.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
