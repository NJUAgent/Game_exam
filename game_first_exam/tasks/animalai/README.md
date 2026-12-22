# Animal-AI

Source: `https://github.com/Kinds-of-Intelligence-CFI/animal-ai` at commit `a6404f8211379eaf9ad19b44b17944354986079c`; Python package `animalai==6.2.0`, Unity binary v4.4.0 downloaded at image build time with the package-pinned Linux SHA-256.

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Collect the green goal in a simple arena | camera PNG + rays + motion state / 9 native discrete actions | green goal 100; else 0 | 500 decisions, 600 s | once | custom YAML, native GoodGoal | goal reward, no bad reward |
| Medium | Climb ramp and collect elevated green goal | same | goal + elevation >=1.2 m 100; else 0 | 800 decisions, 600 s | once | custom YAML ramp/platform | goal + elevation validator |
| Hard | Detour around walls/transparent wall, avoid bad reward, collect goal | same | goal after barrier + no bad reward 100; else 0 | 1000 decisions, 600 s | once | custom YAML maze with BadGoal | barrier-progress validator |
| Expert | Press SpawnerButton, then collect spawned goal | same | button event before goal, no bad reward 100; else 0 | 1500 decisions, 600 s | once | custom YAML SpawnerButton mechanism | event-order validator |

## Native settings
- Engine: native Animal-AI Unity simulator (binary v4.4.0, package `animalai==6.2.0` with `mlagents-envs-aai==1.0.0`), launched in a Python 3.14 sim image under Xvfb + software GL. The package-pinned Unity Linux archive is downloaded in the Docker build and cached at `/srv/animalai-cache`; its SHA-256 is checked by the package downloader.
- Observation: live 84x84 RGB camera PNG plus native raycast vector (100 rays), position (3), velocity (3), health scalar, `steps_left`, and task-progress fields (`goal_collected`, `bad_collected`, `max_elevation`, plus `checkpoint_passed` for Hard, `button_reached` for Expert, `min_elevation` for Medium). No hidden YAML coordinates, button position or spawn location are exposed.
- Actions: 9 native discrete movement/turn enum actions (`noop`, `left`, `right`, `forward`, `forward_left`, `forward_right`, `backward`, `backward_left`, `backward_right`) mapped to Animal-AI's 3x3 `MultiDiscrete` action tuple. Invalid action names raise `ValueError` without stepping.
- Scenarios: four custom frozen YAML arenas (embedded in the adapter, not exposed to the agent) built from native Animal-AI objects: goal navigation, ramp/elevated goal, detour walls + transparent wall + BadGoal, and native SpawnerButton + spawned GoodGoal + BadGoal decoy. No Unity source is modified.
- Objectives and extra validators: native Animal-AI has no success flag for these custom goals beyond the reward/termination event. The adapter records the positive goal reward, negative bad-reward event, button-reached event, barrier-progress event and elevation; `metric_rules.validate_metrics` independently checks `goal_collected`, `bad_collected=false`, ramp `max_elevation`, Hard `checkpoint_step <= goal_step`, and Expert `button_step <= goal_step`. Success is not judged from native `terminated` alone.
- Calibration: frozen reference controllers achieve Easy at decision 17, Medium at 15 (max elevation ~2.08 m), Hard barrier 198 / goal 444, Expert button 7 / goal 13. Decision budgets 500/800/1000/1500 and 600 s wall-clock per exam; the initial pin is a frozen static scenario/config hash (scenario YAML SHA-256 + seed + resolution + action set + engine commit); this deliberately avoids Unity runtime jitter and fails closed on scenario/engine changes.
- Audit display: `adapter.frame()` returns the live Animal-AI camera frame (84x84 RGB; the audit pipeline scales/saves it); it never decides the grade.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `animalai-goal-easy-i01-standard` | `goal-easy` | `AnimalAI-GoalEasy` | 500 decisions |
| `animalai-ramp-medium-i02-standard` | `ramp-medium` | `AnimalAI-RampMedium` | 800 decisions |
| `animalai-detour-hard-i03-standard` | `detour-hard` | `AnimalAI-DetourHard` | 1000 decisions |
| `animalai-button-expert-i04-standard` | `button-expert` | `AnimalAI-ButtonExpert` | 1500 decisions |

## Interface audit / calibration TODO
- The Unity Linux binary is downloaded from the upstream release and cached inside the sim image; build network access is required (the downloader checks the pinned SHA-256).
- All four animalai tasks were launched and exercised in a local Linux container under Xvfb; the frozen reference controllers hit the objectives at the calibrated decisions above and the extra validators pass.
- The threshold/pin is the static scenario/config hash, not a live Unity observation hash, because Unity startup jitter and rendering timing make frame/state hashes non-deterministic; instance/config changes still fail closed.
- `oracle = none`: no solution files are shipped; no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [AnimalAI-GoalEasy](demo-goal-easy.md) — Collect the green goal in the native Animal-AI arena using camera, raycasts and motion state.
- [AnimalAI-RampMedium](demo-ramp-medium.md) — Climb the ramp and reach the elevated green goal in the custom Animal-AI arena.
- [AnimalAI-DetourHard](demo-detour-hard.md) — Detour around walls and a transparent wall, avoid the red danger reward, and collect the green goal.
- [AnimalAI-ButtonExpert](demo-button-expert.md) — Find and press the SpawnerButton to spawn the green goal, then collect it while avoiding the red danger reward.

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym, YGOEnv, CREATE, Evolution Gym and Animal-AI; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
