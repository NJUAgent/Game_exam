# WitnessBench

## Independent map scores in 0.4.0

The default suite groups 100 boards into ten ten-map exams. Each successful native confirmation earns 0.1 within its exam and one point out of 100 overall. `SKIP` and the per-map limit forfeit a single board. The position in `map_results` identifies the original map. Unattempted maps receive zero. The [selection protocol](PLANNING.md) explains how the 80 advanced layouts were chosen. The two original pairs are TW08 then TW11 and FV01 then FV02. Each family opens five exams.

The eight advanced tasks contain 80 distinct deterministic boards. The simulator reads only clues from `boards.json` and overrides the native level configuration hook. The upstream game owns moves, confirmation, failures, reset and victory. The initial fingerprint binds the ordered ten layouts, including those still to come. The agent receives the current text board through the normal client. Every acceptance check uses the native rule and can accept paths different from the reference. Reference counts include each confirmation and are upper bounds on the optimum.

| Ordered sets | Family | Reference actions | Per-level action counts |
|---|---|---:|---|
| `fv03-tw12` | fv | 343 | 21 / 22 / 21 / 21 / 22 / 29 / 39 / 49 / 58 / 61 |
| `fv03-tw13` | fv | 354 | 21 / 22 / 21 / 22 / 22 / 31 / 38 / 57 / 58 / 62 |
| `fv04-tw12` | fv | 386 | 28 / 24 / 24 / 31 / 22 / 40 / 44 / 53 / 62 / 58 |
| `fv04-tw13` | fv | 368 | 26 / 24 / 28 / 29 / 27 / 32 / 38 / 48 / 58 / 58 |
| `tw12-fv03` | tw | 360 | 29 / 38 / 54 / 59 / 63 / 24 / 23 / 21 / 22 / 27 |
| `tw12-fv04` | tw | 361 | 29 / 38 / 48 / 58 / 62 / 27 / 25 / 27 / 23 / 24 |
| `tw13-fv03` | tw | 393 | 33 / 38 / 61 / 79 / 73 / 22 / 21 / 22 / 22 / 22 |
| `tw13-fv04` | tw | 366 | 29 / 42 / 49 / 58 / 59 / 29 / 27 / 24 / 26 / 23 |

The historical 14-task selection is available separately with `--game-suite witnessbench-legacy --standard`.

## Original validation tasks

The eight original rule-discovery tasks use line puzzles from [fleet-ai/witnessbench](https://github.com/fleet-ai/witnessbench) (arXiv 2609.32208) through the Game Exam client.

- **Engine**: `arcengine` 0.9.3 with the WitnessBench game modules; every episode is one game of five levels, played in order.
- **Action**: six enum actions — `ACTION1`-`ACTION4` move the path tip, `ACTION5` checks the level rule, `RESET` restarts the current level (completed levels are kept; the engine's own protocol admits RESET).
- **Observation**: the board as text, rendered the way the WitnessBench harness shows it (grid, legend, cell content, actions and budget). The level rules stay hidden; the agent discovers them by playing.
- **Legacy scoring**: the primary score is the fraction of solved maps; `levels_completed` and `steps` are retained context.

### Engine and protocol

- The pinned commit is `678d557a96cb0903151e9f0a783e53c438b77a81`; the packages are installed from the repository source at task-image build time, not committed here.
- The native per-level action budget (300 actions, the harness's `MAX_STEPS_PER_LEVEL`) is reported as `truncated`; `max_steps` (1500) mirrors 300 actions per level for five levels.
- The engine's action semantics (the Actions block) are reported from adapter-side bookkeeping: moves show use counts and no-op rates, CONFIRM shows rejected presses. No-op detection compares the harness's own `state_key`, which ignores the flagged cells the next action clears.
- The games are the paper's validation set (tw08/tw11/tw12/tw13 and fv01-fv04); each task's reference solution is an offline search that reuses the game's own rule check, so the solutions replay to a win.

## 0.2.0 multi-game challenges

The eight original prompts and instances are unchanged. Six additional exams run complete games back to back in one session. Each game keeps its five levels, hidden rule, controls and 300-action level cap. Every action also consumes one step of a published overall budget. Starting the next game costs no action. The text header tracks the current set, cleared levels and total steps remaining. A reset only affects the current level. Success requires every level.

| Set order | Tier | Levels | Reference actions | Maximum actions | Majority family |
|---|---|---:|---:|---:|---|
| `tw08-tw11` | paired | 10 | 77 | 116 | tw |
| `fv04-fv02` | paired | 10 | 136 | 204 | fv |
| `tw13-tw12` | advanced | 10 | 150 | 203 | tw |
| `fv03-fv01` | advanced | 10 | 178 | 241 | fv |
| `tw12-fv03-tw08` | expert | 15 | 213 | 267 | tw |
| `fv01-tw13-fv04` | expert | 15 | 205 | 257 | fv |

The paired, advanced and expert budgets are the combined reference path lengths multiplied by 1.50, 1.35 and 1.25 respectively, rounded up. Reference lengths are sufficient paths, with no claim of optimality. Longer expert sessions change rule family twice. Each series contributes once, to its majority family. Retain the original eight-trial report separately when comparing versions.

## Checking the references

Run this from the checkout root in an environment with the benchmark's native dependencies. This check validates the initial fingerprint, public action grammar, step budget, terminal success and metrics.

```bash
python game_first_exam/tests/benchmarks/witnessbench/check_references.py '*-standard'
python game_first_exam/tests/benchmarks/witnessbench/check_planning.py
```

The planning check reconstructs all 80 layouts from the public text observations. It compares each reconstructed board against the simulator configuration and checks uniqueness, clue coverage, resets, rejected confirmations, valid solutions and zero-score truncation.

Run `check_series_deadlines.py` in the same directory to exercise the trusted service and grader. Each series finishes on the exact last action, then runs again with one extra reset and must fail at the cap.

Run the complete isolated client and verifier through Harbor with a fresh job name.

```bash
harbor run --game-suite witnessbench --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir "$PWD/jobs" --job-name "witnessbench-oracle-$(date +%Y%m%d-%H%M%S)"
```
