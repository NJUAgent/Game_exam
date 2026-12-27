# animalai-button-expert-i04-standard

| | |
|---|---|
| Benchmark | Animal-AI |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Animal-AI has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `animalai` / `game-agent` |
| Family / instance | `button-expert` / seed 3 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.14-slim-bookworm@sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7` |

## Task
In the frozen Animal-AI arena, press the SpawnerButton (which spawns the GoodGoal) and then collect the spawned green goal without collecting the red BadGoal.

## Difficulty
Expert Animal-AI exam: causal interactive mechanism (native SpawnerButton) with an event-order validator independent of the native success flag.

## Reference solution
The native Harbor Oracle replays 13 public actions via GameClient. It stops on the first terminal snapshot. The solution is not included in the simulator or agent image.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the extra Animal-AI validators accept the episode (`goal_collected`, `bad_collected=false`, elevation for Medium, `checkpoint_step <= goal_step` for Hard, `button_step <= goal_step` for Expert), `native_steps` equals the accepted decision count, and `native_max_steps` equals the frozen budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) from the live camera frames; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
