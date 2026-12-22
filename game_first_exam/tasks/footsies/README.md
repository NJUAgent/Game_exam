# FootsiesGym

Source: `https://github.com/como-research/FootsiesGym` at commit `f0c36a81686b409a427e05ced0098ed5c65b78ad` (`footsies-gym==1.2.0`, GPL-3.0).
Paper: FootsiesGym: A Fighting Game Benchmark for Two-Player Zero-Sum Imperfect-Information Games (arXiv:2607.06514).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Beat a frozen random-action opponent | per-agent structured fight state / 6 discrete actions | win 100; fail 0 | 4000 steps, 600 s | once | fixed seed | [] |
| Medium | Beat a frozen distance-aware attacking FSM opponent | same | win 100; fail 0 | 4000 steps, 600 s | once | FSM opponent | [] |
| Hard | Beat three different frozen opponents (attacking, defensive, bait/counter) and win all three | same | all three wins 100; else 0 | 4000 steps and 600 s per game (3 games, 1800 s total) | once per game | opponent policies not disclosed | [] |
| Expert | Play five duels against the frozen strong policy and win at least four | same | 4+ wins 100; else 0 | 4000 steps and 600 s per game (5 games, 3000 s total) | once per game | fixed strong policy (upstream Footsies BattleAI rule policy; no pretrained weights are published upstream) | [] |

## Native settings
- Engine: `footsiesgym.make(backend='c', device='cpu', headless=True, ...)` (the C/CUDA port of HiFight's Footsies, bit-identical to the Unity game; the C library compiles on first use).
- Observation: the adapter exposes the native per-agent info dictionary of both fighters as JSON (`p1_position_x`/`p2_position_x`, velocities, `p1_vital_health`/`p2_vital_health`, `p1_guard_health`/`p2_guard_health`, current action ids/frames, hit-stun, facing, special-charge progress, `round_states`, `frame_counts`, `dones`, `rewards`), plus `legal_actions`. The 88-wide encoded feature vector is an internal C-backend detail and is not exposed.
- Actions: the native discrete 6-action space (`none`, `back`, `forward`, `attack`, `back_attack`, `forward_attack`; `use_special_charge_action=False`).
- Opponents on seat p2 (all frozen in the adapter and driven from the native info state): `random` = seeded uniform random over the 6 actions (new `np.random.default_rng` per game, fixed seed); `fsm_attack` = distance-aware attack FSM (approaches beyond 2.2 and attacks in range); `fsm_defend` = defensive FSM (retreats/blocks while the opponent attacks, pokes periodically at close range); `counter` (also `competitive`/`strong`/`bait`) = the upstream hand-coded Footsies BattleAI (`footsiesgym.footsies.game.footsies_bot.FootsiesBot`, seeded).
- Multi-game exams: the adapter owns the game sequence inside one episode (no agent-controlled reset). Each game is a fresh native environment with the same frozen 4000-step budget; the public `step` counts accepted actions across games, and the observation exposes the game number, finished-game wins and wins required. Ground truth of a counted win requires the native round to terminate (KO) with seat p1's reward higher than seat p2's; a per-game step-budget timeout is not a win.
- Extra verifier: `metric_rules.validate_metrics` checks the per-game counters (`phases_played == phases_total`, `phases_won`, `phases_terminated`) against the instance's required wins and the adapter's success flag; success is not taken from the native terminated flag alone.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `footsies-random-fight-i01-standard` | `random-fight` | `Footsies-RandomFight` | 4000 steps |
| `footsies-attack-fsm-i02-standard` | `attack-fsm` | `Footsies-AttackFSM` | 4000 steps |
| `footsies-three-opponents-i03-standard` | `three-opponents` | `Footsies-ThreeOpponents` | 12000 steps |
| `footsies-five-strong-games-i04-standard` | `five-strong-games` | `Footsies-FiveStrongGames` | 20000 steps |

## Interface audit / calibration TODO
- `initial_state_sha256` is calibrated from a real `footsies-gym==1.2.0` C-backend reset (deterministic; the pin fails closed on a different build).
- The Expert exam's "strong policy" is the frozen upstream rule AI (FootsiesBot); no pretrained Footsies policy weights are published upstream, so a trained-policy opponent remains a TODO.
- The adapter was exercised against a real footsies-gym 1.2.0 C-backend run on Linux with the redesigned page suite; the multi-game state machine, per-game win counters and initial_state_sha256 pins are calibrated from real runs.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [Footsies-RandomFight](demo-random-fight.md) — Win a Footsies duel against a frozen seeded random-action opponent (FootsiesGym).
- [Footsies-AttackFSM](demo-attack-fsm.md) — Win a Footsies duel against a frozen distance-aware attack FSM opponent (FootsiesGym).
- [Footsies-ThreeOpponents](demo-three-opponents.md) — Win three Footsies duels against three different frozen opponents (FootsiesGym).
- [Footsies-FiveStrongGames](demo-five-strong-games.md) — Win at least four of five Footsies duels against the frozen strong rule policy (FootsiesGym).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
