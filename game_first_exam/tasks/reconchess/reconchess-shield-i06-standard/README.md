# reconchess-shield-i06-standard

| | |
|---|---|
| Benchmark | ReconChess |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: this task evaluates the native player interface only) |
| Simulator / robot | `reconchess` / `game-agent` |
| Family / instance | `shield` / seed 4441 |
| Oracle | `none` — The native local referee was exercised for both seats. No guaranteed winning policy is bundled. |
| Agent time budget | 900 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Capture the opposing king before the opponent captures yours. Use the feedback for your own seat only. Each turn has a sense phase (a square such as `e4` reveals a 3 by 3 neighborhood) and a move phase (a UCI string such as `e2e4`). The action `pass` skips either phase. Inspect `phase`, `sense_actions`, `move_actions`, `sense_result`, `last_move` and `opponent_capture`. A candidate move can be blocked or shortened by a hidden piece. The native limit is 120 full turns. Only a win earns credit.

## Difficulty
The ReconChess-LocalGame-v1 instance allows 240 actions and 900 seconds. See [exam design](../../../benchmarks/reconchess/README.md) for the controls and scoring rule.

## Reference solution
No solution is distributed with this task.

## Verification
The isolated grader checks the simulator's sealed trajectory and native metrics. The suite rubric aggregates these measurements across the scheduled trials.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details
| | |
|---|---|
| Protocol | game-standard/2.2 |
| Instance seed | 4441 |
| Agent color | black |
