# Animal-AI

Source: `https://github.com/Kinds-of-Intelligence-CFI/animal-ai` at commit `a6404f8211379eaf9ad19b44b17944354986079c`; Python package `animalai==6.2.0`, Unity binary v4.4.0 downloaded at image build time with the package-pinned Linux SHA-256.

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Collect the green goal in a simple arena | camera PNG + rays + motion state / 9 native discrete actions | green goal 100; else 0 | 500 decisions, 600 s | none | custom YAML, native GoodGoal | goal reward, no bad reward |
| Medium | Climb ramp and collect elevated green goal | same | goal + elevation >=1.2 m 100; else 0 | 800 decisions, 600 s | none | custom YAML ramp/platform | goal + elevation validator |
| Hard | Detour around walls/transparent wall, avoid bad reward, collect goal | same | goal after barrier + no bad reward 100; else 0 | 1000 decisions, 600 s | none | custom YAML maze with BadGoal | barrier-progress validator |
| Expert | Press SpawnerButton, then collect spawned goal | same | button proximity by the goal step, no bad reward 100; else 0 | 1500 decisions, 600 s | none | custom YAML SpawnerButton mechanism | event-order validator |

## Native settings
- Engine: native Animal-AI Unity simulator (binary v4.4.0, package `animalai==6.2.0` with `mlagents-envs-aai==1.0.0`), launched in a Python 3.14 sim image under Xvfb + software GL. The package-pinned Unity Linux archive is downloaded in the Docker build and cached at `/srv/animalai-cache`; its SHA-256 is checked by the package downloader.
- Observation: live 84x84 RGB camera PNG plus native raycast vector (100 values across five ray directions), position (3), velocity (3), health scalar, `steps_left`, and task-progress fields (`goal_collected`, `bad_collected`, `max_elevation`, plus `checkpoint_passed` for Hard, `button_reached` for Expert, `min_elevation` for Medium). No hidden YAML coordinates, button position or spawn location are exposed.
- Actions: 9 native discrete movement/turn enum actions (`noop`, `left`, `right`, `forward`, `forward_left`, `forward_right`, `backward`, `backward_left`, `backward_right`) mapped to Animal-AI's 3x3 `MultiDiscrete` action tuple. Invalid action names raise `ValueError` without stepping.
- Scenarios: four custom frozen YAML arenas (embedded in the adapter, not exposed to the agent) built from native Animal-AI objects: goal navigation, ramp/elevated goal, detour walls + transparent wall + BadGoal, and native SpawnerButton + spawned GoodGoal + BadGoal decoy. No Unity source is modified.
- Objectives and extra validators: native Animal-AI has no success flag for these custom goals beyond the reward/termination event. The adapter records the positive goal reward, negative bad-reward event, button proximity checkpoint, barrier-progress event and elevation; `metric_rules.validate_metrics` independently checks `goal_collected`, `bad_collected=false`, ramp `max_elevation`, Hard `checkpoint_step <= goal_step`, and Expert `button_step <= goal_step`. Success is not judged from native `terminated` alone.
- Calibration: frozen reference controllers achieve Easy at decision 17, Medium at 15 (max elevation ~2.08 m), Hard barrier 198 / goal 444, Expert button proximity 7 / goal 13. Decision budgets 500/800/1000/1500 and 600 s wall-clock per exam; the initial pin is a frozen static scenario/config hash (scenario YAML SHA-256 + seed + resolution + action set + engine commit); this deliberately avoids Unity runtime jitter and fails closed on scenario/engine changes.
- Audit display: `adapter.frame()` returns the live Animal-AI camera frame (84x84 RGB; the audit pipeline scales/saves it); it never decides the grade.
- Network: use the restricted Harbor launch below.

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `animalai-goal-easy-i01-standard` | `goal-easy` | `AnimalAI-GoalEasy` | 500 decisions |
| `animalai-ramp-medium-i02-standard` | `ramp-medium` | `AnimalAI-RampMedium` | 800 decisions |
| `animalai-detour-hard-i03-standard` | `detour-hard` | `AnimalAI-DetourHard` | 1000 decisions |
| `animalai-button-expert-i04-standard` | `button-expert` | `AnimalAI-ButtonExpert` | 1500 decisions |

## Integration and review

All four exams select `coding`. A Python program reads structured state and PNGs and submits one choice per public GameClient call. No separate model observation transport, GUI, keyboard controls or viewer is exposed. The client is action-stepped. Waiting consumes wall time only. A health check precedes both session monitoring and agent startup. The server checks stale and illegal actions before stepping. The public step cap equals the configured exam budget.

Each task gives 100 for completing its objective and 0 otherwise. Native incremental rewards are summed separately. Rank by completion score, keeping equal scores tied. The shared `family_macro` reducer weights the four families equally in a complete suite. A partial run, missing evidence or infrastructure failure cannot establish a full-suite ranking.

Use the standard restricted launcher on Harbor 0.31.0. The upstream source template is rewritten during staging. The restricted Oracle receives only access to `sim` over the internal bridge. Simulator and verifier have no external access, and the independent grader reads sealed records. The separate offline comparison test is a development test, not part of grading.

```bash
RCB_LIMITS_ENFORCE=1 harbor run --game-suite animalai --standard --game-network restricted \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name animalai-check -y
```

### Native comparison

The [comparison](../../tests/native_animalai.py) used a separate Unity process and the same arena, seed and actions. It checked each public state, reward and native ending against the Gymnasium wrapper. Unity startup and physics contacts can produce small floating point differences across processes. The test checks the adapter against its own raw observation exactly, bounds independent sensor drift and reports camera mean absolute error. The cross-process baseline on the four calibration trajectories matched all rewards, terminal flags and rendered pixels. Maximum sensor drift was 0.00000525 on Button.

The scenario commit identifies the upstream [environment repository](https://github.com/Kinds-of-Intelligence-CFI/animal-ai/tree/a6404f8211379eaf9ad19b44b17944354986079c), not a build of the [separately distributed Python package](https://github.com/Kinds-of-Intelligence-CFI/animal-ai-package). The package downloads the Linux v4.4.0 binary and verifies its SHA-256. The adapter uses the package's native discrete pairs. Turning right is 1, left is 2. Version 0.2.0 corrects the earlier reversed labels and translates the reference strings to preserve the same underlying trajectories. The fingerprint now includes the mapping. The button flag means horizontal distance below 1.7 units, not a callback from Unity. Only the native button can spawn the required positive goal. The detour checkpoint is z >= 24. The 500/800/1000/1500 limits are exam decision caps, independent of the arena time limit. A cap-only ending is recorded as a budget stop.

An initial 128-thread container hit its PID ceiling during Unity startup. The simulator now has 256 processes/threads, 2 CPUs and 2 GiB, with bounded OpenBLAS and software-rendering threads. Xvfb runs under Docker init. The agent limits remain unchanged.

## Demo

Per-exam interface demos (committed; one per exam):

- [AnimalAI-GoalEasy](demo-goal-easy.md) — Collect the green goal in the native Animal-AI arena using camera, raycasts and motion state.
- [AnimalAI-RampMedium](demo-ramp-medium.md) — Climb the ramp and reach the elevated green goal in the custom Animal-AI arena.
- [AnimalAI-DetourHard](demo-detour-hard.md) — Detour around walls and a transparent wall, avoid the red danger reward, and collect the green goal.
- [AnimalAI-ButtonExpert](demo-button-expert.md) — Find and press the SpawnerButton to spawn the green goal, then collect it while avoiding the red danger reward.

[Isolated Harbor run and regrade results](VALIDATION.md)

## Sealed evidence in suite 0.2.1

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py animalai` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
