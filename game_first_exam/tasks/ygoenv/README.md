# YGOEnv

Source: `https://github.com/sbl1996/ygo-agent` at commit `dbf5142d49aab2e6beb4150788d4fffec39ae3e5` (`ygoenv` + `ygoai` RNNAgent) with card data `https://github.com/mycard/ygopro-database` and scripts `https://github.com/mycard/ygopro-scripts`.

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Beat the native random-policy opponent with the Blue-Eyes deck | structured card state / legal option index | win 100; fail 0 | 1000 decisions, 600 s | once | fixed deck | [] |
| Medium | Beat the native rule (GreedyAI) opponent with the Blue-Eyes deck | same | win 100; fail 0 | 1500 decisions, 600 s | once | fixed deck/opponent | [] |
| Hard | Beat the frozen pretrained RL policy in at least 3 of 5 duels | same | >=3 duel wins 100; else 0 | 2000 decisions per duel and 3000 s shared by 5 duels | single series | fixed weights, frozen hidden duel seeds | [] |
| Expert | Beat the frozen pretrained RL policy with each of three different hidden decks | same | one win with every deck (all 3 duels) 100; else 0 | 2000 decisions per duel and 1800 s shared by 3 duels | single series | fixed weights; deck names and seeds hidden; one program for all decks | [] |

## Native settings
- Engine: `ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', ...)` after `ygopro.init_module(cards.cdb, scripts/code_list.txt, deck_dir)`, pinned ygo-agent checkout.
- Observation: native ygoenv arrays serialized as JSON (`cards_` 160x41, `global_` 23, `actions_` 24x12, `h_actions_` 32x14, `mask_` 160x14), legal option indices, seat/turn info and duel-progress fields.
- Actions: legal option index as a decimal string.
- Opponents: `random` = native RandomAI (`play_mode='random'`); `rule` = native GreedyAI (`play_mode='bot'`); `pretrained` = upstream ygoai RNNAgent (`play_mode='self'`, seat 1 driven by the release v0.1 `0546_22750M.flax_model` checkpoint downloaded by the sim image).
- Multi-duel exams: the adapter owns the duel sequence inside one episode (fresh native env per duel with frozen seeds and decks; hidden seeds/decks are stored in the frozen instance and not exposed in the observation). Each duel has its own decision budget and the win requires the native duel to finish with the agent seat winning; a budget timeout is not a win. The public `step` counts accepted decisions across duels.
- Extra verifier: `metric_rules.validate_metrics` checks `duels_played == duels_total`, `duels_won >= duels_required`, and the per-duel win requirement; success is computed from the recorded duel results, not from the native terminated flag alone.
- Audit display: the live audit video/frame (`adapter.frame()`) decodes the live observation with exact zone columns from the card sequence bytes, face-up/face-down/ATK/DEF position badges, type colours (monster/spell/trap/fusion/synchro/xyz/link), level/rank/link rating, attribute/race, signed ATK/DEF, counters/disabled flags and XYZ overlay counts. Card names come from legal-action card ids and from unique deck-signature matching against the pinned card database; an ambiguous or unknown card shows its accurate type label instead of a fabricated name (ygoenv's `cards_` tensor leaves the card-id bytes zero, an upstream limitation), and opponent face-down cards / hidden hands stay face-down.


## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `ygoenv-blue-eyes-i01-standard` | `blue-eyes` | `YGOEnv-BlueEyes` | 1000 decisions |
| `ygoenv-mirror-match-i02-standard` | `mirror-match` | `YGOEnv-MirrorMatch` | 1500 decisions |
| `ygoenv-rl-best-of-5-i03-standard` | `rl-best-of-5` | `YGOEnv-RLBestOf5` | 10000 decisions |
| `ygoenv-rl-three-decks-i04-standard` | `rl-three-decks` | `YGOEnv-RLThreeDecks` | 6000 decisions |

## Native behavior and local checks

[Upstream engine](https://github.com/sbl1996/ygo-agent/blob/dbf5142d49aab2e6beb4150788d4fffec39ae3e5/ygoenv/ygoenv/ygopro/ygopro.h) and [opponent](https://github.com/sbl1996/ygo-agent/blob/dbf5142d49aab2e6beb4150788d4fffec39ae3e5/ygoai/rl/jax/agent.py) come from the same pinned checkout. The [source builder](../../benchmarks/ygoenv/build_engine.py) compiles the extension with ygopro-core f9692965 and Lua 5.4. [Build inputs](../../benchmarks/ygoenv/install_engine.py) specify SHA-256 for both archives, the CPU opponent checkpoint, the database and strings. The script archive uses the revision 8e7fde9 required by the [upstream Makefile](https://github.com/sbl1996/ygo-agent/blob/dbf5142d49aab2e6beb4150788d4fffec39ae3e5/Makefile). With card effects enabled the upstream v0.1 CPython 3.12 binary aborted on announce_card in all four tasks. The pinned C++ source implements this message. The engine resolves Lua files under ./script relative to the simulator working directory.

The player selects the native decision row for seat 0. Self-play automatically runs the frozen opponent until control returns or the duel ends. A terminal self-play reward refers to the last acting seat. A positive reward after an opponent move therefore yields a seat 0 loss. The recorded return sums raw rewards across both seats. The series score uses seat 0 victories. Added rules are the decision limits, duel sequence and win threshold. The custom audit display decodes tensors after each accepted decision and does not change gameplay or player observations.

[Native replay](../../tests/native_ygoenv.py) captures both seats' engine actions and replays those inputs in fresh upstream environments. It compares reset tensors, legal option counts, acting seat, rewards, next tensors and terminal flags.

## Native comparison on WSL2

On Linux x86-64, a local CPython 3.12 source build ran in a private network namespace. The second native environment reproduced all ten duels, including automatic opponent decisions. Initial and subsequent tensors, legal counts, acting seat, reward and terminal flags matched at each engine action. These are native replay checks, separate from Harbor results. The test used the checkout's deck files and Makefile script revision, and located the same checkpoint in a temporary directory.

| Family | Public decisions | Seat 0 wins | Native return | Points |
| --- | ---: | ---: | ---: | ---: |
| blue-eyes | 81 | 0/1 | -0.600000 | 0 |
| mirror-match | 131 | 1/1 | 0.562500 | 100 |
| rl-best-of-5 | 340 | 2/5 | -1.509042 | 0 |
| rl-three-decks | 244 | 1/3 | -0.507576 | 0 |

## Agent, clock and ranking

All four tasks bind `coding` to the standard Python GameClient. A program consumes structured state and selects decimal indices. There is no public camera, keyboard, mouse or direct-model action loop. Audit-only frames remain outside the agent. The simulation is action-stepped. The monitor waits for a successful simulator health check and applies a single shared wall clock across all games in an episode.

Use the default restricted Harbor 0.31.0 launcher. Staging permits the reference controller to reach only sim on the isolated bridge. Model hosts are unnecessary for Oracle. The monitor and separate verifier run offline. Build-time source downloads finish before the trial.

```bash
harbor run --game-suite ygoenv --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name ygoenv-oracle -y
```

The shipped Oracle is a partial deterministic baseline. It uses public observations only. No win is guaranteed. The verifier checks the sealed scores and counters independently. For each task, rank by mean binary completion points over valid attempts. Equal scores tie. Summarize the families within each format with equal weight via `family_macro` v1.0.0. An incomplete report has no official macro score. Native return is diagnostic only. Do not pool different observation conditions.

## Local verification

Each branch was tested on WSL2 with Python 3.12 and Harbor 0.31.0. The commands below check all 48 tasks in this branch, the common tests, the Harbor integration and the benchmark scoring rules. For native comparisons, mount this checkout as /repo read-only in the corresponding simulator image and run the native test with networking disabled.

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/test_ygoenv_scoring.py
python /repo/game_first_exam/tests/native_ygoenv.py
```

## Historical interface examples

- [YGOEnv-BlueEyes](demo-blue-eyes.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against the native random-policy opponent (YGOEnv).
- [YGOEnv-MirrorMatch](demo-mirror-match.md) — Win a mirror match with the Blue-Eyes deck against the native GreedyAI rule opponent (YGOEnv).
- [YGOEnv-RLBestOf5](demo-rl-best-of-5.md) — Win at least 3 of 5 consecutive YGOEnv duels with the Blue-Eyes deck against the pretrained RL opponent (YGOEnv).
- [YGOEnv-RLThreeDecks](demo-rl-three-decks.md) — Win one duel with each of three hidden-until-runtime YGOEnv decks against the pretrained RL opponent (YGOEnv).

[Isolated Harbor run and regrade results](VALIDATION.md)

## Sealed evidence in suite 0.2.1

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py ygoenv` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. Separate standings by `duels_total`. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
