# witnessbench-fv04-i01-standard

| | |
|---|---|
| Benchmark | WitnessBench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: WitnessBench has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `witnessbench` / `game-agent` |
| Family / instance | `fv` / seed 0 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win the five-level rule-discovery puzzle `fv04` from the WitnessBench validation set.

- **Task**: complete all five levels; the game's rule is hidden and must be discovered by playing.
- **Observation**: the board as text (grid, legend, cell content, path, budget); no images.
- **Action**: enum actions `ACTION1`-`ACTION4` (moves), `ACTION5` (checks the rule), `RESET` (current level only).
- **Scoring**: primary `map_score`; `levels_completed` and `steps` retained as context.
- **Reference solution**: `solution/actions.json`, an offline search that reuses the game's own rule check, replayed by `solution/solve.sh`; always wins.

See `game_first_exam/benchmarks/witnessbench/README.md` for engine, packaging and deviation notes.

## Difficulty
Single tier, seed 0. Each game of the validation set is its own task; no difficulty variants are frozen.

## Reference solution
See `solution/`.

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
