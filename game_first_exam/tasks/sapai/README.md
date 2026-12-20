# SAPAI Gym

Source: `https://github.com/alexdriedger/sapai-gym` at commit `8d7e317e3bdced94ac95f169895a9b0f9bb18494` plus `https://github.com/manny405/sapai` at commit `e4c2496ded1f4f79cba1de9d10f2e7aaea11829a` (Super Auto Pets simulator; unmodified).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Build a legal team and win one battle | shop/team state JSON / discrete action index | win 100; fail 0 | 100 steps, 600 s | once | fixed random opponent | [] |
| Medium | Reach 5 wins before losing all lives | same | win 100; fail 0 | 500 steps, 600 s | once | fixed opponent pool | [] |
| Hard | Reach 10 wins with at most 2 battle losses | same | 10 wins and <=2 losses 100; else 0 | 1000 steps, 600 s | once | extra win/loss validator; strongest native frozen opponent pool | [] |
| Expert | Reach 10 wins in at least 4 of 5 independent runs with hidden seeds | same | >=4 successful runs 100; else 0 | 1000 steps and 600 s per run (5 runs, 3000 s total) | once per run | hidden frozen run seeds; same policy program must handle all runs | [] |

## Native settings
- Engine: `sapai_gym.SuperAutoPetsEnv` built on the pinned `sapai` simulator; `opponent_generator` is frozen per instance (`random` or the native `biggest_numbers_horizontal` ascending opponent pool).
- Observation: the live player/shop snapshot as JSON (`gold`, `wins`, `lives`, `turn`, `losses`, `max_losses`, `team` pet stats, `shop` slots, `target_wins`, `steps_left`) plus legal action indices and run-progress fields (`run`, `runs_total`, `runs_required_success`, `completed_runs`).
- Audit display: the live audit video/frame (`adapter.frame()`) draws both the agent's own team and the upcoming opponent team read from the simulator's generated opponent list; the opponent team is display-only and is never included in the agent observation or state JSON.
- Actions: legal action index as a decimal string.
- Multi-run exam: the adapter owns the run sequence inside one episode (fresh `Player`/shop per run, hidden frozen seeds, no agent reset). Each run has its own action budget and win/loss validators; the public `step` counts accepted actions across runs. `sapai-gym` has only two native opponent generators (`random` and `biggest_numbers_horizontal`), so the Hard exam reuses the strongest native frozen pool and adds the stricter loss validator instead of inventing a new opponent.
- Extra verifier: `metric_rules.validate_metrics` checks `runs_played == runs_total`, `runs_won >= runs_required_success`, the loss limit when configured, and the target wins; success is computed from the per-run validators, not from the native terminated flag alone.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `sapai-team-building-i01-standard` | `team-building` | `SAPAI-TeamBuilding` | 100 actions |
| `sapai-arena-5wins-i02-standard` | `arena-5wins` | `SAPAI-Arena5Wins` | 500 actions |
| `sapai-arena-10wins-i03-standard` | `arena-10wins` | `SAPAI-Arena10Wins` | 1000 actions |
| `sapai-multi-seed-10wins-i04-standard` | `multi-seed-10wins` | `SAPAI-MultiSeed10Wins` | 5000 actions |

## Interface audit / calibration TODO
- `initial_state_sha256` is calibrated from a real `sapai`/`sapai-gym` run (deterministic with frozen seeds; the pin fails closed on a different build).
- The Hard exam's "strengthened opponent pool" is the strongest native frozen pool (`biggest_numbers_horizontal`); no stronger opponent generator exists upstream.
- The Expert exam uses five hidden frozen run seeds; the seeds are stored in the frozen instance (not shown to the agent).
- The adapter was exercised against a real sapai-gym run on Linux with the redesigned exam suite; the multi-run state machine and validators are calibrated from real runs.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [SAPAI-TeamBuilding](demo-team-building.md) — Build a legal five-pet team and win one battle in Super Auto Pets (SAPAI Gym).
- [SAPAI-Arena5Wins](demo-arena-5wins.md) — Reach five arena wins before losing all lives in Super Auto Pets (SAPAI Gym).
- [SAPAI-Arena10Wins](demo-arena-10wins.md) — Reach ten arena wins with at most two losses in Super Auto Pets (SAPAI Gym).
- [SAPAI-MultiSeed10Wins](demo-multi-seed-10wins.md) — Complete five consecutive Super Auto Pets arena runs with hidden shop seeds; win ten games in at least four runs (SAPAI Gym).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
