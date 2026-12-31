# agenticsts-baseline-strict-i02-standard

| | |
|---|---|
| Benchmark | AgenticSTS |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: AgenticSTS has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `agenticsts` / `game-agent` |
| Family / instance | `silent-a0` / seed 0 |
| Oracle | `partial` — Protocol-only reference enters first combat and passes turns to native loss, not a winning policy. |
| Agent time budget | 3600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win one native Silent/A0 game under the baseline-strict migrated condition. No reset. Native victory scores one, otherwise zero.

## Difficulty
Ten seeds were frozen before model evaluation. All five conditions share the same ten native seeds and initial states.

## Reference solution
Protocol-only reference enters the first combat and passes turns to native loss. It validates interaction, not strategy quality.

## Verification
Separate grading checks sealed native victory, floor, condition and run identity. Engine faults are invalid trials. Context is frozen and checksum-bound.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 4 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 4 GiB |

- GPU: not needed.

## Details

### Notes
Requires licensed STS2 v0.111.1, compatibility Mod 0.5.5-gameexam.2 and a preinitialized run matching instance hashes. Native engine runs on a trusted host, outside agent/HTTP cgroups. This serial deployment mounts only the runner-selected private Unix transport directory into the trusted sidecar. Agent and sidecar use normal isolated Harbor networks. The native HTTP API remains on host loopback 8128. Agent containers receive no host mounts, native API or display access. Per-trial host recordings are indexed separately from Harbor records. This is a Harbor migration, not a paper runtime reproduction; see benchmark README.
