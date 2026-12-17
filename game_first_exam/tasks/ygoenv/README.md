# YGOEnv

Source: `https://github.com/sbl1996/ygo-agent` at commit `dbf5142d49aab2e6beb4150788d4fffec39ae3e5` (unmodified `ygoenv` package; envpool-derived code, Apache-2.0; see the repository licenses).
`ygoenv` is a high-performance Yu-Gi-Oh! environment built on envpool and ygopro-core with a standard gym interface.

## Native settings
- Engine: `ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', num_envs=1, ...)` after `ygoenv.ygopro.init_module(cards.cdb, scripts/code_list.txt, decks)` (the same initialization ygoai's `init_ygopro` does).
- Observation: the native observation dictionary `cards_`, `global_`, `actions_`, `h_actions_`, `mask_` serialized to JSON (leading batch dimension removed); the adapter also exposes the legal option indices, `to_play` and `steps_left`.
- Actions: a legal option index as a text string (0 .. `num_options - 1`).
- Player/opponent: `player=0`; `play_mode` freezes the opponent seat: `random` = native RandomAI, `bot` = native GreedyAI (the opponent seat plays automatically inside the native engine); `self` for the RL-challenge exam, where the adapter drives seat 1 with the upstream pretrained ygoai agent (release v0.1 `0546_22750M.flax_model`, JAX/Flax). Each adapter step is one agent decision.
- Win convention: in bot/random modes the native final reward is relative to the agent seat (`player=0`); in self-play it is relative to the last acting seat (the adapter derives the winner from `to_play` and the final reward; `win_reason` recorded).
- Decks: native deck names (`BlueEyes`) resolved from the pinned repository's `assets/deck/*.ydk`.
- Budget: native decision budgets 1000 / 1000 / 2000 (agent decisions), from the exam table.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Native budget |
|---|---|---|---|
| `ygoenv-blue-eyes-i01-standard` | `blue-eyes` | `YGOEnv-BlueEyes` | 1000 decisions |
| `ygoenv-mirror-match-i02-standard` | `mirror-match` | `YGOEnv-MirrorMatch` | 1000 decisions |
| `ygoenv-rl-challenge-i03-standard` | `rl-challenge` | `YGOEnv-RLChallenge` | 2000 decisions |

## Interface audit / calibration TODO
- `initial_state_sha256` for all three exams is calibrated from a real run of the pinned ygoenv + ygoai build (verified deterministic across two runs); the pin fails closed on a different build.
- The sim image clones the pinned ygo-agent repository, downloads the prebuilt `ygopro_ygoenv_cp312` extension (release v0.1), the card database (mycard/ygopro-database `7b1874301fc1aa52bd60585589f771e372ff52cc`) and the ygopro scripts (mycard/ygopro-scripts `8e7fde9`), and installs `ygoenv` editable. The local demo validated these pieces in a Linux container (pinned extension + card database + scripts + decks).
- The `rl-challenge` exam's opponent is the upstream ygoai RNNAgent (release v0.1 `0546_22750M.flax_model`, JAX/Flax CPU) loaded by the adapter in `play_mode='self'`; a seeded random legal-option agent loses to it in the recorded demo. The checkpoint is downloaded at sim image build.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [YGOEnv-BlueEyes](demo-blue-eyes.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against the native random-policy opponent (YGOEnv).
- [YGOEnv-MirrorMatch](demo-mirror-match.md) — Win a mirror match with the Blue-Eyes deck against the native GreedyAI opponent (YGOEnv).
- [YGOEnv-RLChallenge](demo-rl-challenge.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against a frozen pretrained RL opponent (YGOEnv).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
