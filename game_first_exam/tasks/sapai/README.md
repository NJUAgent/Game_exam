# SAPAI Gym

Source: `https://github.com/alexdriedger/sapai-gym` at commit `8d7e317e3bdced94ac95f169895a9b0f9bb18494` (unmodified; MIT) with its dependency `https://github.com/manny405/sapai` at commit `e4c2496ded1f4f79cba1de9d10f2e7aaea11829a`.

## Native settings
- Engine: `SuperAutoPetsEnv(opponent_generator, valid_actions_only=False)` from `sapai_gym` (old gym API: `reset()` returns the encoded state, `step()` returns 4 values).
- Observation: the adapter exposes the live player state as JSON: `gold`, `wins`, `lives`, `turn`, `team` (5 pet slots: name/attack/health/status or null), `shop` (slots: slot_type/name/cost), `target_wins`, `steps_left`, plus the legal action indices.
- Actions: a legal integer action index as text (the native `Discrete(213)` action space; only the indices in `legal_actions` are accepted).
- Opponent: frozen, seeded opponent generator (`random` for the team-building exam, `biggest_numbers_horizontal` for the arena exams); the generator output is the frozen opponent line-up/pool (seed in the instance).
- Budget: native action budgets 100 / 500 / 1000 (agent actions), from the exam table.
- Objective: the frozen target wins (1 / 5 / 10); the episode ends natively or when the target is reached.
- Scoring: `completion_score` 100/0; the native reward is recorded, not used as score.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Native budget |
|---|---|---|---|
| `sapai-team-building-i01-standard` | `team-building` | `SAPAI-TeamBuilding` | 100 actions |
| `sapai-arena-5wins-i02-standard` | `arena-5wins` | `SAPAI-Arena5Wins` | 500 actions |
| `sapai-arena-10wins-i03-standard` | `arena-10wins` | `SAPAI-Arena10Wins` | 1000 actions |

## Interface audit / calibration TODO
- `initial_state_sha256` is calibrated from a real `sapai-gym` + `sapai@e4c2496d` run (deterministic; the pin fails closed on a different stack).
- `sapai-gym` and `sapai` are not on PyPI: the sim image installs them from their pinned git commits. `sapai@e4c2496d` is the last sapai with the `Shop.shop_slots` API that sapai-gym expects; `gym==0.26.2` and `scikit-learn==1.3.2` are the Python 3.12 compatible pins (the upstream `gym~=0.21.0`/`scikit-learn==1.2.2` pins do not build on 3.12). Verified in a real local run (see the per-exam demos).
- The seeded opponent generation (random/biggest_numbers_horizontal) is our determinism wrapper: the upstream generators use Python/numpy global random; a local rerun reproduced the same fingerprints and outcomes (verified), but the full sim/verifier trial path has not been run yet.
- The JSON player snapshot attributes (team/shop/status) were exercised against the pinned sapai build in the local demo run.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [SAPAI-TeamBuilding](demo-team-building.md) — Build a legal five-pet team and win one battle in Super Auto Pets (SAPAI Gym).
- [SAPAI-Arena5Wins](demo-arena-5wins.md) — Reach five arena wins before losing all lives in Super Auto Pets (SAPAI Gym).
- [SAPAI-Arena10Wins](demo-arena-10wins.md) — Reach ten arena wins before losing all lives in Super Auto Pets (SAPAI Gym).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
