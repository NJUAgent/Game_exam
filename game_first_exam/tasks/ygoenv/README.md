# YGOEnv

Source: `https://github.com/sbl1996/ygo-agent` at commit `dbf5142d49aab2e6beb4150788d4fffec39ae3e5` (unmodified `ygoenv` package; envpool-derived code, Apache-2.0; see the repository licenses).
`ygoenv` is a high-performance Yu-Gi-Oh! environment built on envpool and ygopro-core with a standard gym interface.

## Native settings
- Engine: `ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', num_envs=1, ...)` after `ygoenv.ygopro.init_module(cards.cdb, scripts/code_list.txt, decks)` (the same initialization ygoai's `init_ygopro` does).
- Observation: the native observation dictionary `cards_`, `global_`, `actions_`, `h_actions_`, `mask_` serialized to JSON (leading batch dimension removed); the adapter also exposes the legal option indices, `to_play` and `steps_left`.
- Actions: a legal option index as a text string (0 .. `num_options - 1`).
- Player/opponent: `player=0`; `play_mode` freezes the opponent seat inside the native engine (`random` = native RandomAI, `bot` = native GreedyAI; `self` only for the RL-challenge placeholder). Each adapter step is one agent decision; the opponent seat plays automatically.
- Win convention: in bot/random modes the native final reward is relative to the agent seat (`player=0`); a positive final reward is a win (`win_reason` recorded).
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
- `initial_state_sha256` for `blue-eyes` and `mirror-match` is calibrated from a real run of the pinned ygoenv build (verified deterministic across two runs); the pin fails closed on a different build. The `rl-challenge` exam is not calibrated: its pretrained opponent fails closed (see below).
- The sim image clones the pinned ygo-agent repository, downloads the prebuilt `ygopro_ygoenv_cp312` extension (release v0.1), the card database (mycard/ygopro-database `7b1874301fc1aa52bd60585589f771e372ff52cc`) and the ygopro scripts (mycard/ygopro-scripts `8e7fde9`), and installs `ygoenv` editable. The local demo validated these pieces in a Linux container (pinned extension + card database + scripts + decks).
- The `rl-challenge` exam's pretrained opponent inference is a TODO: the adapter fails closed until the pinned ygoai checkpoint and inference path are shipped.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [YGOEnv-BlueEyes](demo-blue-eyes.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against the native random-policy opponent (YGOEnv).
- [YGOEnv-MirrorMatch](demo-mirror-match.md) — Win a mirror match with the Blue-Eyes deck against the native GreedyAI opponent (YGOEnv).
- [YGOEnv-RLChallenge](demo-rl-challenge.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against a frozen pretrained RL opponent (YGOEnv).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. The real-recorded demos so far are the FootsiesGym ones (see `output/footsies-replays/`); the other benchmarks need their native runtime calibrated first (see the Calibration TODO above).
