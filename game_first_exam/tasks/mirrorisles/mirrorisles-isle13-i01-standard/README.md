# mirrorisles-isle13-i01-standard

| | |
|---|---|
| Benchmark | Mirror Isles |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Mirror Isles has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `mirrorisles` / `game-agent` |
| Family / instance | `isle13` / seed 42 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Clear island 13. Cover all 2 targets with no player left off a target.

## Difficulty
The budget is 65 decisions. The reference route needs 35.

## Reference solution
The oracle uses the public client. The isolated verifier checks the result against native metrics.

## Verification
See `tests/test.sh`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
