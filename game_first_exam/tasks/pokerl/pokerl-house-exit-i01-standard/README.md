# pokerl-house-exit-i01-standard

| | |
|---|---|
| Benchmark | PokeRL |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PokeRL has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pokerl` / `game-agent` |
| Family / instance | `house-exit` / seed 0 |
| Oracle | `none` — No reference solution yet: the PokeRL deployment (Pokemon Red ROM and save states) must be calibrated first (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Leave the protagonist's house: navigate from the bedroom to the front door and step outside. The native house-exit episode ends when the map changes from the house interior to the outside.

## Difficulty
First PokeRL curriculum task: a short indoor navigation puzzle (stairs, NPC, front door) on the Game Boy screen; the frozen 200-step budget is generous.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated. The frozen `initial_state_sha256` is a calibration placeholder until a real ROM and save state are calibrated (see the benchmark README).

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the native objective signal matches the family (see the benchmark README), `native_steps` equals the accepted step count, `native_max_steps` equals the frozen step budget, and a truncation requires the native step budget. It does not replay the trajectory.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
