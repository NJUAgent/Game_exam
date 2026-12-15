# dsle-asylum-25pct-i01-standard

| | |
|---|---|
| Benchmark | DSLE |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: DSLE has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `dsle` / `game-agent` |
| Family / instance | `asylum-25pct` / seed 0 |
| Oracle | `none` — No reference solution yet: the live DSLE deployment must be calibrated first (initial_state_sha256 placeholder; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Deal at least 25% of the Asylum Demon's health as damage on the boosted scenario save.

## Difficulty
Boosted character against the Asylum Demon (the first boss): the damage exam needs a steady attack cadence while surviving the boss's attacks within 120 s of game time.

## Reference solution
None shipped (`oracle = none`): the live DSLE deployment must be calibrated first (`initial_state_sha256` is a placeholder). No reference solution has been validated against a live deployment.

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when `boss_damage_fraction` reaches 0.25 with the player alive (`player_dead` false); `native_steps` equals the accepted step count, `native_return` the sealed return, and a native truncation requires the `max_steps` reason. It does not replay the trajectory.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
