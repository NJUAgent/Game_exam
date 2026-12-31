# SAPAI Gym

Source: `https://github.com/alexdriedger/sapai-gym` at commit `8d7e317e3bdced94ac95f169895a9b0f9bb18494` plus `https://github.com/manny405/sapai` at commit `e4c2496ded1f4f79cba1de9d10f2e7aaea11829a` (Super Auto Pets simulator; unmodified).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Build a legal team and win one battle | shop/team state JSON / discrete action index | win 100; fail 0 | 100 steps, 600 s | once | fixed random opponent | [] |
| Medium | Reach 5 wins before losing all lives | same | win 100; fail 0 | 500 steps, 600 s | once | fixed opponent pool | [] |
| Hard | Reach 10 wins with at most 2 battle losses | same | 10 wins and <=2 losses 100; else 0 | 1000 steps, 600 s | once | extra win/loss validator; strongest native frozen opponent pool | [] |
| Expert | Reach 10 wins in at least 4 of 5 independent runs with hidden seeds | same | >=4 successful runs 100; else 0 | 1000 steps per run and 3000 s shared by 5 runs | single series | hidden frozen run seeds; same policy program must handle all runs | [] |

## Native settings
- Engine: `sapai_gym.SuperAutoPetsEnv` built on the pinned `sapai` simulator; `opponent_generator` is frozen per instance (`random` or the native `biggest_numbers_horizontal` ascending opponent pool).
- Observation: the live player/shop snapshot as JSON (`gold`, `wins`, `lives`, `turn`, `losses`, `max_losses`, `team` pet stats, `shop` slots, `target_wins`, `steps_left`) plus legal action indices and run-progress fields (`run`, `runs_total`, `runs_required_success`, `completed_runs`).
- Audit display: the live audit video/frame (`adapter.frame()`) draws both the agent's own team and the upcoming opponent team read from the simulator's generated opponent list; the opponent team is display-only and is never included in the agent observation or state JSON.
- Actions: legal action index as a decimal string.
- Multi-run exam: the adapter owns the run sequence inside one episode (fresh `Player`/shop per run, hidden frozen seeds, no agent reset). Each run has its own action budget and win/loss validators; the public `step` counts accepted actions across runs. `sapai-gym` has only two native opponent generators (`random` and `biggest_numbers_horizontal`), so the Hard exam reuses the strongest native frozen pool and adds the stricter loss validator instead of inventing a new opponent.
- Extra verifier: `metric_rules.validate_metrics` checks `runs_played == runs_total`, `runs_won >= runs_required_success`, the loss limit when configured, and the target wins; success is computed from the per-run validators, not from the native terminated flag alone.


## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `sapai-team-building-i01-standard` | `team-building` | `SAPAI-TeamBuilding` | 100 actions |
| `sapai-arena-5wins-i02-standard` | `arena-5wins` | `SAPAI-Arena5Wins` | 500 actions |
| `sapai-arena-10wins-i03-standard` | `arena-10wins` | `SAPAI-Arena10Wins` | 1000 actions |
| `sapai-multi-seed-10wins-i04-standard` | `multi-seed-10wins` | `SAPAI-MultiSeed10Wins` | 5000 actions |

## Native behavior and local checks

The simulator imports [SuperAutoPetsEnv](https://github.com/alexdriedger/sapai-gym/blob/8d7e317e3bdced94ac95f169895a9b0f9bb18494/sapai_gym/SuperAutoPetsEnv.py) and [sapai](https://github.com/manny405/sapai/tree/e4c2496ded1f4f79cba1de9d10f2e7aaea11829a). The build loads these archives by digest and uses a CPU inference lock. This avoids the floating sapai dependency and the Gym 0.21 training dependency. Both upstream source trees are unmodified.

Each legal action calls the native step once. The adapter publishes the original observation vector, player and shop fields, and the native legal action indices. The service rejects illegal indices before accounting instead of applying Gym's invalid action penalty. The cumulative return sums Gym's immediate outputs, each equal to current wins divided by ten on legal play. It cannot rank games fairly because longer games can score higher returns. One and five win targets and the third loss in hard mode use the declared policy stop. Native terminal flags still reflect Gym's ten wins, elimination or turn limit. The adapter adds action cutoffs and the five-arena wrapper. It never requires exactly five pets.

[Native replay](../../tests/native_sapai.py) uses the public baseline and then directly recreates the engine with the same seed, opponent pool and decisions. It compares the native reset, subsequent vectors, legal sets, rewards and done flags. Under a network-disabled CPU container the four runs matched, including all five arenas in the last task.

| Family | Decisions | Completion |
| --- | ---: | ---: |
| team-building | 5 | 100 |
| arena-5wins | 46 | 0 |
| arena-10wins | 37 | 0 |
| multi-seed-10wins | 273 | 0 |

These are native comparison results. Audit frames show the team and opponent without granting the player access to the upcoming opponent.

## Agent, clock and ranking

All four tasks bind `coding` to the standard Python GameClient. A program consumes structured state and selects decimal indices. There is no public camera, keyboard, mouse or direct-model action loop. Audit-only frames remain outside the agent. The simulation is action-stepped. The monitor waits for a successful simulator health check and applies a single shared wall clock across all games in an episode.

Use the default restricted Harbor 0.31.0 launcher. Staging permits the reference controller to reach only sim on the isolated bridge. Model hosts are unnecessary for Oracle. The monitor and separate verifier run offline. Build-time source downloads finish before the trial.

```bash
harbor run --game-suite sapai --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name sapai-oracle -y
```

The shipped Oracle is a partial deterministic baseline. It uses public observations only. No win is guaranteed. The verifier checks the sealed scores and counters independently. For each task, rank by mean binary completion points over valid attempts. Equal scores tie. Summarize the families within each format with equal weight via `family_macro` v1.0.0. An incomplete report has no official macro score. Native return is diagnostic only. Do not pool different observation conditions.

## Local verification

Each branch was tested on WSL2 with Python 3.12 and Harbor 0.31.0. The commands below check all 48 tasks in this branch, the common tests, the Harbor integration and the benchmark scoring rules. For native comparisons, mount this checkout as /repo read-only in the corresponding simulator image and run the native test with networking disabled.

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/test_sapai_scoring.py
python /repo/game_first_exam/tests/native_sapai.py
```

## Historical interface examples

- [SAPAI-TeamBuilding](demo-team-building.md) — Build a legal team and win one battle in Super Auto Pets (SAPAI Gym).
- [SAPAI-Arena5Wins](demo-arena-5wins.md) — Reach five arena wins before losing all lives in Super Auto Pets (SAPAI Gym).
- [SAPAI-Arena10Wins](demo-arena-10wins.md) — Reach ten arena wins with at most two losses in Super Auto Pets (SAPAI Gym).
- [SAPAI-MultiSeed10Wins](demo-multi-seed-10wins.md) — Complete five consecutive Super Auto Pets arena runs with hidden shop seeds; win ten games in at least four runs (SAPAI Gym).

[Isolated Harbor run and regrade results](VALIDATION.md)

## Sealed evidence in suite 0.2.1

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py sapai` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. Separate standings by `runs`. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
