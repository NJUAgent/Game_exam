# create-cannon-medium-i02-standard

| | |
|---|---|
| Benchmark | CREATE |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: CREATE has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `create` / `game-agent` |
| Family / instance | `cannon-medium` / seed 1 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10-slim-bookworm@sha256:5be5aaecb962a41567bc8041f1e9e3432cb085b037fe057f9a562630b2e4b370` |

## Task
Make the marker ball hit the red target ball and then guide the target to the green goal in the native CREATE Cannon level, using at least two valid tool placements.

## Difficulty
Medium CREATE exam: the native Cannon level requires combining two tools to route the marker/target; the initial inventory and deterministic scene are frozen.

## Reference solution
The native Harbor Oracle replays 14 public actions via GameClient. It stops on the first terminal snapshot. The solution is not included in the simulator or agent image.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the extra CREATE validators accept the episode (`goal_hit`, target movement/hit where required, minimum real tool placements, zero invalid/blocked placements, and for Expert the ordered marker/target/final events), `native_steps` equals the accepted action count, and `native_max_steps` equals the frozen budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the native arena; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
