# pyleste-room-100m-i01-standard

| | |
|---|---|
| Benchmark | Pyleste |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Pyleste has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pyleste` / `game-agent` |
| Family / instance | `room-100m` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Clear the native 100 m (first) room of Celeste Classic: leave the room through the top edge before the frame budget ends.

## Difficulty
Native first room of Celeste Classic: a short climb out of the starting room using the native jump and dash physics; the frozen budget is generous.

## Reference solution
See `solution/`. `solve.sh` replays `actions.json` through the public client: 67 frames to the room exit (replay-verified against the pinned emulator).

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only for the native room-exit outcome (`outcome = "exited"`), `native_frames` equals the accepted step count, `native_max_frames` equals the frozen frame budget, and the outcome is consistent with the native ending. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the cart sprite sheet and the original Lua `_draw` sequence; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
