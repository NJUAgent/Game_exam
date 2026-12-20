# orbitwars-outnumbered-i01-standard

| | |
|---|---|
| Benchmark | Orbit Wars |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: Orbit Wars has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `orbitwars` / `game-agent` |
| Family / instance | `outnumbered` / seed 1013 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win 4 matches of up to 90 turns each. Start with 5 ships against navigator (19 ships), vanguard (19 ships), sentinel (22 ships).

## Difficulty
Each match uses a fresh map. A sole first place by total ships on planets and in flight earns one win. Ties, defeats and unplayed matches earn none. The primary score is wins divided by the number of scheduled matches. The binary success flag requires winning every match.

Read game.spec()["series"] for map seeds, opening ship counts, opponent styles and the per-match turn cap. Each side starts on one planet. Only the opening stock differs from the native setup. A match ends at the turn cap or once at most one side survives. The next match then starts automatically inside the same session and time budget. In the observation, match_number starts at 1, step is the current map's turn, and completed_matches lists the results. Clear any map-specific plans at a change of match_number. For expected_step always use the outer state["step"], which counts all decisions across matches.

## Reference solution
The oracle uses the public client. The isolated verifier checks the result against native metrics.

## Verification
See `tests/grade.py`.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
