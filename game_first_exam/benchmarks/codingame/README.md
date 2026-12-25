# CodinGame

CodinGame adds 15 games across three code-submission suites. Each coding agent gets 600 seconds to practise on a public scenario and save one Python policy to `/app/output/bot.py`. After Harbor closes authoring, a native referee supplies each frozen policy with observations on stdin and reads its actions on stdout.

| Suite | Tested seats | Configuration count |
| --- | ---: | ---: |
| `codingame-one` | 1 | 5 |
| `codingame-two` | 2 | 6 |
| `codingame-three` | 3 | 5 |

See [the exam and scoring guide](TRACKS.zh.md) for the games, native rules and score aggregation.

The instruction revision is `codingame-one` 1.5.0 and `codingame-two` and `codingame-three` 1.4.0. Each task renders its own English instructions. Selenia City, Code a la Mode and Legends of Code & Magic also provide a game-specific offline reference at `/app/manual.md`. Regenerate the tasks and rebuild their author environments before collecting new results. Keep earlier submissions under their original suite versions.

## Authoring on Harbor

Use Harbor 0.23.0 and Python 3.12. Build the native bundle with `prepare_native.py` and `extend_native.py` from the upstream revisions in `exams.json`. Keep the compiled bundle, private schedules and evaluation records outside the checkout.

```bash
efe run --game-suite codingame-two --list
efe run --game-suite codingame-two --family ants \
  --codingame-native "$NATIVE_BUNDLE" --codingame-schedule "$AUTHORING_SCHEDULE" \
  --codingame-oracle -a oracle --jobs-dir "$JOBS"
```

The operator-only authoring schedule maps multiplayer exams to a signed 64-bit `seed` and a list of distinct `styles`, one per fallback opponent. The frozen-author workflow grades delivery, and the arena chooses its own formal seeds. To stage all solo exams for external formal matches, pass `--codingame-freeze-solo`. A solo Harbor smoke can use private `case` or `cases` entries. The registered Selenia City and Bender tasks always freeze for an external case series.

To run a real model, use a native Harbor agent config with `-c`, a compatible `--codingame-agent-base` and one `--codingame-agent-host` per authorized provider host. Prepare independent authoring jobs for each tested seat. For official runs, isolate model traffic from author commands in the agent runtime. Keep credentials and runtime configuration on the operator side.

## Formal matches and reporting

```bash
seed_args=()
while IFS= read -r seed; do seed_args+=(--seed "$seed"); done < "$FORMAL_SEEDS"
python scripts/run_codingame_arena.py --track two --environment "$TASK_ENV" \
  --policy "$FROZEN_A" --policy "$FROZEN_B" "${seed_args[@]}" \
  --require-cutoff --viewer --output "$ARENA_OUT"
```

Supply at least ten distinct seeds for a duel and four for a three-seat match. The arena fills all seat orders for every seed. For fixed-opponent Ants, use `--track one --fixed-tier strong` with one tested policy. For solo games use twenty distinct private cases, passed via repeated `--case` for BlockOut and Minesweeper or through a revision-bound `--solo-schedule` for Selenia City and Bender. Each optimization case declares a relative file path, SHA-256 and positive integer target. Mean Max writes native frames to `game.json` and uses a separate replay viewer.

### Evidence required for scoring

Regenerate the task environments before running the arena. Each seat writes the digest of the policy it launches. After the full schedule completes, the operator-side arena writes `evidence.json` (`codingame-arena-evidence/1.0`). It binds the frozen roster to the ordered cases or seeds, seat assignments, policy digests and exact native game bytes. Keep this receipt and the series directory under operator control. The hashes detect inconsistent files and depend on the integrity of the receipt itself.

Keep `roster.json`, `evidence.json`, `policy-*.py`, solo `cases/`, each `match-NNN/game.json` and `launched-*` marker, `results.json` and `summary.json` together. Replay paths are relative to the series root. The reporter derives scores, timeouts, ranks, winners and credits from the scheduled native files and checks both result tables. Missing evidence, substitutions and conflicts stop the command before it prints a report. Series produced before this evidence format require a new arena run with the original frozen policies and schedule. Do not reconstruct receipts from old results.

### Score reports

`scripts/report_codingame_scores.py` reads arena output directories without changing their records. Supply the tested entrants in the same order across games using repeated `--entrant`. Pass `--track one`, `two` or `three` to select a suite. The report publishes 0–100 suite scores only when all games are present. A partial suite retains per-game scores and lists the missing games. Both suite totals are null. Compare single-agent reports with matching schedule digests and authoring budgets. Multiplayer reports can also use `--margin-calibration` with a pre-registered JSON file:

```json
{
  "schema": "codingame-margin/1.0",
  "games": {
    "ants": {"revision": "<referee revision>", "scale": 100, "calibration": "<independent calibration run>"}
  }
}
```

The scale above illustrates the file format. Freeze actual scales from independent calibration before the evaluated matches. The report always retains win-based points and includes normalized margins only for games with calibrated numeric scores. It also reports the margin coverage and within-game mean raw gaps.

## Isolation

The public practice service provides seat observations and a result summary. The practice client gives the bot a minimal environment. The host cutoff stops the author before formal competition. The arena checks the frozen source against Harbor's snapshot and requires practice receipts. Each formal seat has its own IPC volume and runs without a network on a read-only root filesystem. Keep the native turn limits and use separate physical cores for timing-sensitive matches.
