# YGOEnv

Source: `https://github.com/sbl1996/ygo-agent` at commit `dbf5142d49aab2e6beb4150788d4fffec39ae3e5` (unmodified `ygoenv` package; envpool-derived code, Apache-2.0; see the repository licenses).
`ygoenv` is a high-performance Yu-Gi-Oh! environment built on envpool and ygopro-core with a standard gym interface.

## Native settings
- Engine: `ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', num_envs=1, ...)` (envpool gymnasium interface).
- Observation: the native observation dictionary (card/global/action/history arrays) serialized to JSON lists; the adapter also exposes the legal option indices and `to_play`.
- Actions: a legal option index as a text string (0 .. `num_options - 1`).
- Step: one adapter step applies the agent's decision on seat 0 and then lets the frozen opponent policy play its interleaved decisions until the turn returns to seat 0 or the duel ends.
- Win convention: ygoenv's final reward is from the perspective of the player who acted last (`to_play` before the final step); the adapter derives the winner from `to_play` and the final reward (`r` info field when present).
- Budget: native decision budgets 1000 / 1000 / 2000 (agent decisions), from the exam table.
- Opponents: `random` (seeded RNG), `rule` (placeholder deterministic "first legal option" baseline), `pretrained` (fail closed until the pinned ygoai checkpoint and inference path are shipped).
- Deck assets: the frozen `BlueEyes.ydk` deck from the pinned repository (`assets/deck/BlueEyes.ydk`) on both seats.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Native budget |
|---|---|---|---|
| `ygoenv-blue-eyes-i01-standard` | `blue-eyes` | `YGOEnv-BlueEyes` | 1000 decisions |
| `ygoenv-mirror-match-i02-standard` | `mirror-match` | `YGOEnv-MirrorMatch` | 1000 decisions |
| `ygoenv-rl-challenge-i03-standard` | `rl-challenge` | `YGOEnv-RLChallenge` | 2000 decisions |

## Interface audit / calibration TODO
- `initial_state_sha256` is a calibration placeholder and the simulator fails closed on the fingerprint pin until recalibrated against a real ygoenv build.
- The sim image clones the pinned ygo-agent repository, downloads the prebuilt ygopro_ygoenv extension (release v0.1, cp312) and builds the card database (`make assets`, network at image build). Its build has not been verified on the development host.
- The rule-based opponent is the placeholder "first legal option" baseline; replace it with a real rule policy before official use.
- The RL-challenge opponent inference path is a TODO and fails closed: ship the pinned ygoai checkpoint and the inference code, then calibrate.
- The observation-field description / reward convention must be verified against a real build.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [YGOEnv-BlueEyes](demo-blue-eyes.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against a random-policy opponent (YGOEnv).
- [YGOEnv-MirrorMatch](demo-mirror-match.md) — Win a mirror match with the Blue-Eyes deck against the frozen rule-based opponent (YGOEnv).
- [YGOEnv-RLChallenge](demo-rl-challenge.md) — Win a Yu-Gi-Oh! duel with the Blue-Eyes deck against a frozen pretrained RL opponent (YGOEnv).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. The real-recorded demos so far are the FootsiesGym ones (see `output/footsies-replays/`); the other benchmarks need their native runtime calibrated first (see the Calibration TODO above).
