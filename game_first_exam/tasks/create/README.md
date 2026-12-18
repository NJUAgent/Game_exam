# CREATE

Source: `https://github.com/clvrai/create` at commit `8d180cbdca01f4561655b889e82325a387afbeb6` (MIT; installed from the pinned git checkout inside the sim image).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Push: guide the target to the goal | PNG image + frozen tool inventory / text `"<tool_index> <x> <y>"` | goal + valid tool placement 100; else 0 | 15 placements, 600 s | once | native `CreateLevelPush_Det-v0` | target/goal, valid placement count, step budget |
| Medium | Cannon: marker hits target then target reaches goal | same | goal + marker hit + >=2 valid tools 100; else 0 | 20 placements, 600 s | once | native `CreateLevelCannon_Det-v0` | native marker/goal, tool legality, minimum tools |
| Hard | Seesaw: redirect falling target to goal | same | goal + target moved + >=2 valid tools 100; else 0 | 30 placements, 600 s | once | native `CreateLevelSeesaw_Det-v0`; calibrated budget | extra tool-legality/minimum-tools validator |
| Expert | Chain: marker goal ??target goal ??final goal | same | all ordered events + final goal + >=2 valid tools 100; else 0 | 25 placements, 600 s | once | custom frozen `CreateLevelChainExam_Det-v0` JSON | event order verifier, target/goal, tool legality |

## Native settings
- Engine: native CREATE Gym environments (old gym API, `gym==0.15.3`, `pymunk==5.5.0`, `pygame==2.5.2`; installed in the sim image from the pinned upstream commit). The deterministic `_Det` level classes are used.
- Observation: the native rendered image (336x336 PNG) plus the frozen curated 19-tool inventory (`index`, `tool_id`, `type`, `label`, parameters), `steps_left` and `placed_tools`. No hidden level JSON, target/goal coordinates or validator internals are exposed.
- Actions: text `"<tool_index> <x> <y>"`, where `tool_index` selects an entry of the observed `tools` list and `x`,`y` are native CREATE normalized placement coordinates in [-1, 1]. The native `no_op` tool is included so the policy can wait without placing a tool.
- Curated tool profile `curated-v1`: 18 deterministic tools selected from the upstream `ToolGenerator` (ramps, trampolines, seesaws, cannons, fans, belts, boxes/balls, bucket/funnel) plus `no_op`; this is a deliberate benchmark deviation to freeze a small reproducible inventory (the upstream full train split has 939 tool variants). Parameter selection and order are fixed by the pinned create commit.
- Budgets: each experiment is calibrated against the pinned engine; the Push/Cannon/Seesaw/Chain reference controllers finish at steps 11/14/30/11 (limit 15/20/30/25). The proposed 15-step Seesaw suggestion was too small for the frozen inventory, so Hard is calibrated to 30 placements.
- Tool legality: the adapter uses the native CREATE placement steps and records `invalid_actions` (out-of-range) and `blocked_actions` (overlap/collision); success requires zero invalid/blocked placements. A real tool placement is needed for the minimum-tool validator (`no_op` does not count).
- Expert Chain JSON: a frozen custom JSON level built on the native marker level schema with one `marker_sec_goals` entry, one `target_sec_goals` entry and the final goal. The adapter records the first step each event is completed and requires `marker_goal_step <= target_goal_step <= goal_hit_step`; this is verified in `metric_rules.py`, not inferred from the native terminated flag alone.
- Audit display: `adapter.frame()` returns the live native rendered arena (336x336 RGB); the audit video is recorded from these frames and never decides the grade.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `create-push-easy-i01-standard` | `push-easy` | `CREATE-PushEasy` | 15 placements |
| `create-cannon-medium-i02-standard` | `cannon-medium` | `CREATE-CannonMedium` | 20 placements |
| `create-seesaw-hard-i03-standard` | `seesaw-hard` | `CREATE-SeesawHard` | 30 placements |
| `create-chain-expert-i04-standard` | `chain-expert` | `CREATE-ChainExpert` | 25 placements |

## Interface audit / calibration TODO
- Initial state hashes were calibrated from real deterministic runs of the pinned CREATE checkout (Push `2ebed0b5...`, Cannon `11ac9d68...`, Seesaw `0a993a67...`, Chain `c597493f...`).
- The exact Solver actions are not shipped as task solutions (`oracle = none`); demo recordings were produced with the calibration controllers. Any environment rebuild that changes the pinned commit, library stack, curated inventory or Chain JSON changes the calibrated hashes and fails closed.
- `ceiling` / future work: the full upstream 939-tool split is not exposed; the curated inventory is a deliberate, documented benchmark configuration. No Harbor oracle or coding-agent trial has been run yet.
- No game assets are redistributed; the sim image clones the pinned upstream checkout.

## Demo

Per-exam interface demos (committed; one per exam):

- [CREATE-PushEasy](demo-push-easy.md) — Guide the target ball to the goal in the native CREATE Push level using the frozen tool inventory.
- [CREATE-CannonMedium](demo-cannon-medium.md) — Use the available tools to make the target ball reach the goal in the native CREATE Cannon level.
- [CREATE-SeesawHard](demo-seesaw-hard.md) — Redirect the falling target in the native CREATE Seesaw level to the goal using at least two tools.
- [CREATE-ChainExpert](demo-chain-expert.md) — Solve the hidden multi-stage CREATE Chain level in the required event order.

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym, YGOEnv, CREATE, Evolution Gym and Animal-AI; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
