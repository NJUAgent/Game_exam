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
In Cannon, use the blue marker to hit the red target and get the target into the green goal. This level requires marker contact before the target can activate the goal.

## Difficulty
Describe this game's task-specific difficulty in its README.

## Reference solution
Harbor's Oracle plays 17 public actions through the native ending. The fixed solution demonstrates feasibility on this seed.

## Verification
Earn 100 points if the native engine records the red target reaching the green goal. Otherwise earn 0. The separate verifier checks sealed native flags, first event steps, counts and total return. The audit video is independent of the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details

### Interface
The original 84x84 Gym observation and 40 sampled inventory entries are available through GameClient. The native upper limit is 31 decisions. The 1024x1024 audit view is recorded separately.
