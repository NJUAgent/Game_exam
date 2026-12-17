# footsies-competitive-fight-i03-standard

| | |
|---|---|
| Benchmark | FootsiesGym |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: FootsiesGym has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `footsies` / `game-agent` |
| Family / instance | `competitive-fight` / seed 2 |
| Oracle | `none` — No reference solution yet: the FootsiesGym stack must be calibrated first (initial_state_sha256 placeholder; the rule opponents are frozen placeholders; see the benchmark README). |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win a Footsies duel against the frozen competitive opponent: seat p2 uses a stronger attack/spacing rule. The duel ends when the native round ends (KO) or the native step budget is exhausted.

## Difficulty
Third FootsiesGym exam: beat the frozen competitive opponent; the exam table asks for a trained policy opponent, which is a placeholder rule until a pinned policy is shipped.

## Reference solution
None shipped (`oracle = none`). No reference solution has been validated; the competitive opponent is a frozen rule placeholder. The frozen `initial_state_sha256` is a calibration placeholder until a real footsies-gym run is calibrated (see the benchmark README).

## Verification
The isolated verifier checks the sealed trusted record: `completion_score` is 100 only when the native round ended with seat p1's total duel reward higher than seat p2's, `native_steps` equals the accepted step count, `native_max_steps` equals the frozen step budget, and a truncation requires the native step budget. It does not replay the trajectory. The simulator writes a live audit video (`replay.mp4`, `replay.last.png`) rendered from the live state; it never decides the grade.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
