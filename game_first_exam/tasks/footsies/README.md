# FootsiesGym

Source: `https://github.com/como-research/FootsiesGym` at commit `f0c36a81686b409a427e05ced0098ed5c65b78ad` (`footsies-gym==1.2.0`, GPL-3.0).
Paper: FootsiesGym: A Fighting Game Benchmark for Two-Player Zero-Sum Imperfect-Information Games (arXiv:2607.06514).

## Native settings
- Engine: `footsiesgym.make(backend='c', device='cpu', headless=True, ...)` (the C/CUDA port of HiFight's Footsies, bit-identical to the Unity game; the C library compiles on first use).
- Observation: the adapter exposes the native per-agent info dictionary of both fighters as JSON (`p1_position_x`/`p2_position_x`, velocities, `p1_vital_health`/`p2_vital_health`, `p1_guard_health`/`p2_guard_health`, current action ids/frames, hit-stun, facing, special-charge progress, `round_states`, `frame_counts`, `dones`, `rewards`), plus `legal_actions`. The 88-wide encoded feature vector is an internal C-backend detail and is not exposed.
- Actions: the native discrete 6-action space (`none`, `back`, `forward`, `attack`, `back_attack`, `forward_attack`; `use_special_charge_action=False`).
- Opponent on seat p2: `attack` = frozen always-attack policy; `counter` and `competitive` = the upstream hand-coded Footsies BattleAI (`footsiesgym.footsies.game.footsies_bot.FootsiesBot`, seeded).
- Budget: native `max_t = 3600` steps (the exam table's 3600-step limit), `frame_skip=4`, `action_delay=8`.
- Win signal: the native round rewards (the adapter compares the total duel reward of both seats at the native ending).
- Scoring: `completion_score` 100/0.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Native budget |
|---|---|---|---|
| `footsies-basic-fight-i01-standard` | `basic-fight` | `Footsies-BasicFight` | 3600 steps |
| `footsies-counter-attack-i02-standard` | `counter-attack` | `Footsies-CounterAttack` | 3600 steps |
| `footsies-competitive-fight-i03-standard` | `competitive-fight` | `Footsies-CompetitiveFight` | 3600 steps |

## Interface audit / calibration TODO
- `initial_state_sha256` is calibrated from a real `footsies-gym==1.2.0` C-backend reset (deterministic; the pin fails closed on a different build).
- The competitive exam's "learned policy" opponent is still the frozen rule AI placeholder; replace it with a pinned trained policy (with weights) before official use.
- The adapter was exercised against a real footsies-gym 1.2.0 C-backend run on Linux (see the per-exam demos): the observation now comes from the native per-agent info dictionary. The reward/winner comparison and the initial_state_sha256 pin must still be verified in the full sim/verifier trial path.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [Footsies-BasicFight](demo-basic-fight.md) — Win a Footsies duel against a frozen fixed-attack policy opponent (FootsiesGym).
- [Footsies-CounterAttack](demo-counter-attack.md) — Win a Footsies duel against a frozen defensive/counter rule opponent (FootsiesGym).
- [Footsies-CompetitiveFight](demo-competitive-fight.md) — Win a Footsies duel against a frozen competitive rule opponent (FootsiesGym).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
