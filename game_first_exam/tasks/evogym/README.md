# Evolution Gym

Source: `https://github.com/EvolutionGym/evogym` at commit `f63c649c688adda1accad5f86731aad96606388a` (MIT; PyPI release `evogym==2.0.0`, installed inside the sim image).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Walker: reach frozen x progress | numeric observation vector / text actuator vector | COM x reaches target 100; else 0 | 500 steps, 600 s | once | native `Walker-v0`, frozen 2x3 body | COM x threshold, step budget |
| Medium | Catcher: catch and hold falling package | same + package/progress fields | package held >=50 steps above 0.50 m 100; else 0 | 400 steps, 600 s | once | native `Catcher-v0`, frozen 6x16 body + seed | hold-streak validator, independent of native end |
| Hard | PlatformJumper: advance without falling | same | reach target x 0.60 and never fall 100; else 0 | 1000 steps, 600 s | once | native `PlatformJumper-v0`, frozen 2x3 body | extra no-fall/height validator |
| Expert | Climber: climb to frozen height threshold | same | max COM y >= 0.225 100; else 0 | 1000 steps, 600 s | once | native `Climber-v2`, frozen 2x3 body | frozen height validator (80% of reference climb), independent of native end |

## Native settings
- Engine: `evogym==2.0.0` (Gymnasium API, C++ simulator v2.2.5), installed in the sim image from the pinned release. The sim container runs under Xvfb with software GL so `adapter.frame()` can render the live native EvoViewer frame for the audit video.
- Observations: native numeric observation vectors (`state-json-v1`) plus `action_dim`, `steps_left`, `time`, `robot_com`, task progress (`max_com_x`/`max_com_y`, Catcher `package_com`/`hold_streak`/`best_hold_streak`, thresholds). No hidden seeds/package offsets are exposed; the Catcher drop seed is frozen in the instance (task seed).
- Actions: textual space-separated actuator targets, exactly `action_dim` finite floats in [0.6, 1.6] (native EvoGym action bounds; values are not clipped by the adapter). Invalid count/range/format raises `ValueError` without stepping.
- Fixed robot bodies: `body2x3` = `[[3,4,3],[1,1,1]]` (3 actuators) for Walker/PlatformJumper/Climber; `body6x16` (16 actuators, bottom actuator row) for Catcher. Different bodies are fixed per exam, as permitted by the task design; they are documented in the adapter and benchmark README.
- Task objectives are *not* taken from native `terminated`: EvoGym native tasks have no success termination flag for these goals (except failure/orientation and the TimeLimit truncation). The adapter records COM/package/hold/crossing events and `metric_rules.validate_metrics` independently checks the target threshold, Catcher hold streak, PlatformJumper no-fall (`min_com_y >= 0.4`), Climber height and failure-termination conditions.
- Calibration: thresholds are frozen in the instances and validated with real deterministic EvoGym runs. Frozen reference controllers reach the objectives at steps Walker 307, Catcher 165, PlatformJumper 649, Climber 916 (budgets 500/400/1000/1000).
- Upstream 90k+ robot structures and 2.5k+ reference policies are available from the upstream `evogym-datasets` project but are not bundled here; the exam robots and target thresholds are frozen locally and documented.
- Audit display: `adapter.frame()` renders the live native EvoGym EvoViewer frame under Xvfb (downscaled to 600x300 for the audit video); a state fallback is used only if the native renderer is unavailable.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `evogym-walker-easy-i01-standard` | `walker-easy` | `EvoGym-WalkerEasy` | 500 steps |
| `evogym-catcher-medium-i02-standard` | `catcher-medium` | `EvoGym-CatcherMedium` | 400 steps |
| `evogym-platformjumper-hard-i03-standard` | `platformjumper-hard` | `EvoGym-PlatformJumperHard` | 1000 steps |
| `evogym-climber-expert-i04-standard` | `climber-expert` | `EvoGym-ClimberExpert` | 1000 steps |

## Interface audit / calibration TODO
- Initial state hashes are calibrated from real deterministic EvoGym runs (Walker `2e8621fb...`, Catcher `3331f96b...`, PlatformJumper `da416aac...`, Climber `e243fb7c...`); changing the body profile, package seed, engine build or thresholds fails closed.
- No reference solution files are shipped (`oracle = none`); the per-exam demos were recorded with the frozen calibration controllers.
- The thresholds are calibrated to the frozen reference controllers rather than the upstream full robot/policy datasets; the Hard/Expert thresholds are documented progress thresholds (PlatformJumper target x 0.60 m, Climber target height 0.225 m = 80% of the reference climb above start). No Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [EvoGym-WalkerEasy](demo-walker-easy.md) — Move the fixed soft robot to the frozen target x threshold in the native EvoGym Walker task.
- [EvoGym-CatcherMedium](demo-catcher-medium.md) — Catch the falling box with the fixed soft robot and hold it above the threshold for 50 steps (EvoGym Catcher).
- [EvoGym-PlatformJumperHard](demo-platformjumper-hard.md) — Advance the fixed soft robot across the native EvoGym PlatformJumper level without falling.
- [EvoGym-ClimberExpert](demo-climber-expert.md) — Climb the fixed soft robot in the native EvoGym Climber-v2 level to the frozen height threshold.

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym, YGOEnv, CREATE, Evolution Gym and Animal-AI; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
