# pokerl-pallet-town-i02-standard

| | |
|---|---|
| Benchmark | PokeRL |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PokeRL has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pokerl` / `game-agent` |
| Family / instance | `pallet-town` / seed 1 |
| Oracle | `none` — No reference solution yet: the PokeRL deployment (Pokemon Red ROM and save states) must be calibrated first (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Explore Pallet Town and reach the tall grass in the north so the native exploration objective triggers. The native episode ends when the player stands in the grass or a battle starts.

## Difficulty
Second PokeRL curriculum task: a longer overworld walk through Pallet Town to the tall grass; the frozen 500-step budget leaves room for exploration.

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
