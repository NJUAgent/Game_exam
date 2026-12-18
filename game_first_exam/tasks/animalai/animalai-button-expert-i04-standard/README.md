# animalai-button-expert-i04-standard

| | |
|---|---|
| Benchmark | Animal-AI |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Animal-AI has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `animalai` / `game-agent` |
| Family / instance | `button-expert` / seed 3 |
| Oracle | `none` — No solution file shipped (oracle = none). The four Animal-AI custom YAML exams were launched in a local Linux container against the pinned animalai package/Unity binary; frozen reference controllers reached each objective at decisions 17/15/444/13 (Hard barrier at 198, Expert button at 7,13). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.14-slim-bookworm@sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7` |

## Task
In the frozen Animal-AI arena, press the SpawnerButton (which spawns the GoodGoal) and then collect the spawned green goal without collecting the red BadGoal.

## Difficulty
Expert Animal-AI exam: causal interactive mechanism (native SpawnerButton) with an event-order validator independent of the native success flag.

## Reference solution
No solution file is shipped (`oracle = none`). The frozen reference controller reaches the button at decision 7 and collects the spawned goal at decision 13; the initial pin is the frozen scenario hash. The frozen `initial_state_sha256` is calibrated from the frozen scenario/config hash; changing the scenario YAML, engine build, seed, resolution or action set fails closed.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the extra Animal-AI validators accept the episode (`goal_collected`, `bad_collected=false`, elevation for Medium, `checkpoint_step <= goal_step` for Hard, `button_step <= goal_step` for Expert), `native_steps` equals the accepted decision count, and `native_max_steps` equals the frozen budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) from the live camera frames; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
