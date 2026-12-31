# puzzlejax-multi-word-dictionary-game-l00-i01-standard

| | |
|---|---|
| Benchmark | PuzzleJAX |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: one isolated native level, no local reset) |
| Simulator / robot | `puzzlejax` / `game-agent` |
| Family / instance | `Multi-word_Dictionary_Game` / seed 0 |
| Oracle | `partial` — Ten native paired-engine transitions; no complete winning policy is provided for this game. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Solve the first native level using official ASCII observations and public rules.

## Difficulty
Native PuzzleScript rules with a 100-action public evaluation budget.

## Reference solution
Partial ten-action native transition calibration; not a winning oracle.

## Verification
Independent offline verifier checks sealed native success, reward and step metrics.
Native RGB sprite frames are recorded as audit evidence, not agent observations.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 4 GiB | 512 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details
| | |
|---|---|
| Key | Value |
| Task | Multi-word_Dictionary_Game, level 0 |
