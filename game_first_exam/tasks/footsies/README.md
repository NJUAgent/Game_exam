# FootsiesGym

Source: `https://github.com/como-research/FootsiesGym` with engine core at commit `f0c36a81686b409a427e05ced0098ed5c65b78ad` (`footsies-gym==1.2.0`, GPL-3.0).
Paper: FootsiesGym: A Fighting Game Benchmark for Two-Player Zero-Sum Imperfect-Information Games (arXiv:2607.06514).

## Exams

| Exam | Task | Input / output | Scoring | Limit | Notes |
|---|---|---|---|---|---|
| Easy | Beat a frozen random-action opponent | per-agent structured fight state / 6 discrete actions | win 100; fail 0 | 4000 steps, 600 s | fixed seed |
| Medium | Beat a frozen distance-aware attacking FSM opponent | same | win 100; fail 0 | 4000 steps, 600 s | FSM opponent |
| Hard | Beat three different frozen opponents (attacking, defensive, bait/counter) and win all three | same | all three wins 100; else 0 | 4000 steps per game and 1800 s shared | opponent policies not disclosed |
| Expert | Play five duels against the frozen strong policy and win at least four | same | 4+ wins 100; else 0 | 4000 steps per game and 3000 s shared | fixed strong policy (upstream Footsies BattleAI rule policy; no pretrained weights are published upstream) |

## Native settings
- Engine: `footsiesgym.make(backend='c', device='cpu', headless=True, ...)`. The C library is compiled during the image build.
- The adapter returns the 88 native P1 features, public fight fields, P1 charge and dash readiness, legal actions and series progress. It filters the opponent's three private inputs from the debugging info.
- Actions: the native discrete 6-action space (`none`, `back`, `forward`, `attack`, `back_attack`, `forward_attack`; `use_special_charge_action=False`).
- Opponents on seat p2 (all frozen in the adapter and driven from the native info state): `random` = seeded uniform random over the 6 actions (new `np.random.default_rng` per game, fixed seed); `fsm_attack` = distance-aware attack FSM (approaches beyond 2.2 and attacks in range); `fsm_defend` = defensive FSM (retreats/blocks while the opponent attacks, pokes periodically at close range); `counter` (also `competitive`/`strong`/`bait`) = the upstream hand-coded Footsies BattleAI (`footsiesgym.footsies.game.footsies_bot.FootsiesBot`, seeded).
- Multi-game exams: the adapter owns the game sequence inside one episode (no agent-controlled reset). Each game is a fresh native environment with the same frozen 4000-step budget; the public `step` counts accepted actions across games, and the observation exposes the game number, finished-game wins and wins required. Ground truth of a counted win requires the native round to terminate (KO) with seat p1's reward higher than seat p2's; a per-game step-budget timeout is not a win.
- Extra verifier: `metric_rules.validate_metrics` checks the per-game counters (`phases_played == phases_total`, `phases_won`, `phases_terminated`) against the instance's required wins and the adapter's success flag; success is not taken from the native terminated flag alone.
- The verifier recounts the wins from individual duel lengths, native terminations and zero-sum rewards. A native series lead can fall short of the exam target.

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `footsies-random-fight-i01-standard` | `random-fight` | `Footsies-RandomFight` | 4000 steps |
| `footsies-attack-fsm-i02-standard` | `attack-fsm` | `Footsies-AttackFSM` | 4000 steps |
| `footsies-three-opponents-i03-standard` | `three-opponents` | `Footsies-ThreeOpponents` | 12000 steps |
| `footsies-five-strong-games-i04-standard` | `five-strong-games` | `Footsies-FiveStrongGames` | 20000 steps |

## Demo

Per-exam interface demos (committed; one per exam):

- [Footsies-RandomFight](demo-random-fight.md) — Win a Footsies duel against a frozen seeded random-action opponent (FootsiesGym).
- [Footsies-AttackFSM](demo-attack-fsm.md) — Win a Footsies duel against a frozen distance-aware attack FSM opponent (FootsiesGym).
- [Footsies-ThreeOpponents](demo-three-opponents.md) — Win three Footsies duels against three different frozen opponents (FootsiesGym).
- [Footsies-FiveStrongGames](demo-five-strong-games.md) — Win at least four of five Footsies duels against the frozen strong rule policy (FootsiesGym).

## Harbor 0.31.0 and agent selection

All tasks declare `coding` through `metadata.agent_instructions.by_type` and use `client_exam.py` with `GameClient`. A controller reads structured fight state and chooses one of six enum actions for up to 20,000 steps. The direct text template accepts a different observation profile. These tasks have action-stepped time and no image input, canvas or viewer. No direct model or desktop interface is registered.

Use the default `restricted` launch. The public source template is rewritten by `game_network.stage` before trial execution. Setup and the separate verifier are offline. The agent reaches `sim` and at most the approved model host. The simulator has only an internal bridge. Both main and the resource monitor depend on the simulator's HTTP health check. The check uses `/status` so warm-up spends no game time.

Rank by descending mean primary score per family, then average families equally within one complete format and observation mode. Equal scores tie. The report exposes a partial observed macro when families are missing. Each planned task contributes one valid result. The report rejects duplicate attempts for the same task. A selected subset can be complete for its own report, so compare the selected task list with the frozen suite before publishing a full-suite score. Never count missing infrastructure results as losses. Keep native returns and binary success rates separate.

The shared `Game` service validates the public grammar before it counts a submission. An optional read-only `is_legal_action` check handles state-dependent constraints. A rejected action leaves the observation and step intact. A simulator exception invalidates the trial. The monitor starts after the simulator becomes healthy. The service timer starts on first observation or accepted action. The client caps its displayed time by the remaining session budget.

See [validation and limitations](VALIDATION.md).

## Reference runs

Suite 0.3.2 includes a fixed-seed control sequence for each task. Harbor uploads it to the Oracle only. The script uses the same public GameClient and decision budget as a coding submission. These trajectories check reproducibility and grading, not generalization.

## Sealed evidence in suite 0.3.2

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py footsies` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. Separate standings by `hide_opponent` and `wins_required`. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
