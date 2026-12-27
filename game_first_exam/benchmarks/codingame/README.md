# CodinGame

CodinGame adds 15 games across three code-submission suites. Each coding agent gets 600 seconds to practise on a public scenario and save one Python policy to `/app/output/bot.py`. After Harbor closes authoring, a native referee supplies each frozen policy with observations on stdin and reads its actions on stdout.

| Suite | Tested seats | Configuration count |
| --- | ---: | ---: |
| `codingame-one` | 1 | 5 |
| `codingame-two` | 2 | 6 |
| `codingame-three` | 3 | 5 |

See [the exam and scoring guide](TRACKS.zh.md) for the games, native rules and score aggregation.

All three suites use version 2.0.0. See [the stage-one checks](VALIDATION.md).
Every task declares only `coding`. The agent reads the rules, practises and writes a standalone Python program. The native player protocol is a persistent process with text stdin/stdout. It has no direct model action loop, screenshots, desktop or interactive viewer. Selenia City, Code a la Mode and Legends of Code & Magic include an offline manual.

## Authoring on Harbor

Use Python 3.12 and Harbor 0.31.0. Build the native bundle from the pinned revisions with `prepare_native.py` and `extend_native.py` as described in the scoring guide. Keep compiled files, private cases, schedules and job directories outside the checkout. The following example prepares only Selenia City. Omit `--exam selenia` to build all referees. Use a fresh output directory.

```bash
python scripts/prepare_codingame_suite.py --native "$NATIVE_BUNDLE" --output "$ENGINES" --exam selenia
harbor run --game-suite codingame-one --standard --list
harbor run --game-suite codingame-one --standard --family selenia --game-network restricted \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords \
  --jobs-dir "$JOBS" --job-name selenia-oracle -y
```

Use Docker with the containerd image store to resolve locally built files images by digest. The operator prebuilds the local practice base from the verified native bundle. Harbor prepares the task images and uses image IDs at runtime. Keep the local engine store trusted and record its IDs. A local revision tag alone cannot authenticate the engine.

For changes to tasks or bundled files, update the files image version when its contents change, run `python scripts/prepare_codingame_suite.py --render`, inspect the generated changes and run `python ci_checks/check-games.py`.

Run independent trials for each tested seat. The shared submission verifier checks the collected source and the sim's practice receipts. The Harbor primary score (0 or 1) measures delivery only. Use each successful trial's `artifacts/app/output/bot.py` as a policy path and keep the entire trial. Set `TASK_ENV` to the corresponding directory under `$ENGINES`, for example `$ENGINES/ants` for the duel below.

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

Use the restricted Game Exam launcher. It narrows the repository source allowlist to the isolated sim and, for installed agents, the authorized inference route. The agent shares no writable volume with the sim. The public client identifies the two fixed practice endpoints, `sim:8787` for control and `sim:8788` for the player stream, with HTTP Upgrade requests to `/practice`. After the service accepts the upgrade and receives an acknowledgement, it sends the first line. The bot runs with a minimal environment and reads only its native player stream. The client receives the public result on the control connection.

Harbor 0.31.0 collects the author output and stops the author before the monitor and the practice service seal their records, in that order. The offline verifier checks each raw practice replay. For release, the arena also requires a consistent verdict, resource samples, output hash and a post-stop seal within the 600-second budget. Each formal seat has a private IPC volume, no network and a read-only root filesystem. Use separate physical cores for timing-sensitive matches.
