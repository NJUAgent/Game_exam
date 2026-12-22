# YGOEnv

Source: `https://github.com/sbl1996/ygo-agent` at commit `dbf5142d49aab2e6beb4150788d4fffec39ae3e5` (`ygoenv` + `ygoai` RNNAgent) with card data `https://github.com/mycard/ygopro-database` and scripts `https://github.com/mycard/ygopro-scripts`.

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Beat the native random-policy opponent with the Blue-Eyes deck | structured card state / legal option index | win 100; fail 0 | 1000 decisions, 600 s | once | fixed deck | [] |
| Medium | Beat the native rule (GreedyAI) opponent with the Blue-Eyes deck | same | win 100; fail 0 | 1500 decisions, 600 s | once | fixed deck/opponent | [] |
| Hard | Beat the frozen pretrained RL policy in at least 3 of 5 duels | same | >=3 duel wins 100; else 0 | 2000 decisions and 600 s per duel (5 duels, 3000 s total) | once per duel | fixed weights, frozen hidden duel seeds | [] |
| Expert | Beat the frozen pretrained RL policy with each of three different hidden decks | same | one win with every deck (all 3 duels) 100; else 0 | 2000 decisions and 600 s per duel (3 duels, 1800 s total) | once per duel | fixed weights; deck names and seeds hidden; one program for all decks | [] |

## Native settings
- Engine: `ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', ...)` after `ygopro.init_module(cards.cdb, scripts/code_list.txt, deck_dir)`, pinned ygo-agent checkout.
- Observation: native ygoenv arrays serialized as JSON (`cards_` 160x41, `global_` 23, `actions_` 24x12, `h_actions_` 32x14, `mask_` 160x14), legal option indices, seat/turn info and duel-progress fields.
- Actions: legal option index as a decimal string.
- Opponents: `random` = native RandomAI (`play_mode='random'`); `rule` = native GreedyAI (`play_mode='bot'`); `pretrained` = upstream ygoai RNNAgent (`play_mode='self'`, seat 1 driven by the release v0.1 `0546_22750M.flax_model` checkpoint downloaded by the sim image).
- Multi-duel exams: the adapter owns the duel sequence inside one episode (fresh native env per duel with frozen seeds and decks; hidden seeds/decks are stored in the frozen instance and not exposed in the observation). Each duel has its own decision budget and the win requires the native duel to finish with the agent seat winning; a budget timeout is not a win. The public `step` counts accepted decisions across duels.
- Extra verifier: `metric_rules.validate_metrics` checks `duels_played == duels_total`, `duels_won >= duels_required`, and the per-duel win requirement; success is computed from the recorded duel results, not from the native terminated flag alone.
- Audit display: the live audit video/frame (`adapter.frame()`) decodes the live observation with exact zone columns from the card sequence bytes, face-up/face-down/ATK/DEF position badges, type colours (monster/spell/trap/fusion/synchro/xyz/link), level/rank/link rating, attribute/race, signed ATK/DEF, counters/disabled flags and XYZ overlay counts. Card names come from legal-action card ids and from unique deck-signature matching against the pinned card database; an ambiguous or unknown card shows its accurate type label instead of a fabricated name (ygoenv's `cards_` tensor leaves the card-id bytes zero, an upstream limitation), and opponent face-down cards / hidden hands stay face-down.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `ygoenv-blue-eyes-i01-standard` | `blue-eyes` | `YGOEnv-BlueEyes` | 1000 decisions |
| `ygoenv-mirror-match-i02-standard` | `mirror-match` | `YGOEnv-MirrorMatch` | 1500 decisions |
| `ygoenv-rl-best-of-5-i03-standard` | `rl-best-of-5` | `YGOEnv-RLBestOf5` | 10000 decisions |
| `ygoenv-rl-three-decks-i04-standard` | `rl-three-decks` | `YGOEnv-RLThreeDecks` | 6000 decisions |

## Interface audit / calibration TODO
- `initial_state_sha256` is calibrated from real pinned ygoenv + ygoai runs (deterministic; the pin fails closed on a different build).
- The Expert exam's three hidden decks are frozen in the instance; they must be runnable by the pretrained checkpoint (validated in calibration).
- The adapter was exercised against real ygoenv/ygoai runs on Linux with the redesigned exam suite; the multi-duel state machine and validators are calibrated from real runs.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [YGOEnv-BlueEyes](demo-blue-eyes.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against the native random-policy opponent (YGOEnv).
- [YGOEnv-MirrorMatch](demo-mirror-match.md) — Win a mirror match with the Blue-Eyes deck against the native GreedyAI rule opponent (YGOEnv).
- [YGOEnv-RLBestOf5](demo-rl-best-of-5.md) — Win at least 3 of 5 consecutive YGOEnv duels with the Blue-Eyes deck against the pretrained RL opponent (YGOEnv).
- [YGOEnv-RLThreeDecks](demo-rl-three-decks.md) — Win one duel with each of three hidden-until-runtime YGOEnv decks against the pretrained RL opponent (YGOEnv).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).

The recorded return sums rewards from each accepted decision and the automatic opponent moves it triggers. In self-play the final reward is relative to the acting seat. The series score uses seat 0 victories across all scheduled duels.
