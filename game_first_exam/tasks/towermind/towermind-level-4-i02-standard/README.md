# towermind-level-4-i02-standard

| | |
|---|---|
| Benchmark | TowerMind |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this exam uses the live benchmark interface) |
| Simulator / robot | `towermind` / `game-agent` |
| Family / instance | `level-4` / seed 203 |
| Oracle | `partial` — The fixed wait policy verifies the native terminal result and records the unattended baseline. |
| Agent time budget | 3600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.10.12-slim-bookworm@sha256:4d440b214e447deddc0a94de23a3d97d28dfafdf125a8b4bb8073381510c9ee2` |

## Task
Defend the base in native TowerMind level 4.

## Difficulty
Native level 4, seed 203.

## Reference solution
The fixed wait policy verifies the native terminal result and records the unattended baseline.

## Verification
The fixed Unity build checks the initial state digest from suite preparation. The verifier checks the sealed action transcript, natural ending and remaining health. Video is diagnostic only.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
