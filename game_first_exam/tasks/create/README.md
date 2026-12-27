# CREATE

Source: `https://github.com/clvrai/create` at commit `8d180cbdca01f4561655b889e82325a387afbeb6` (MIT; installed from the pinned git checkout inside the sim image).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Push: guide the target to the goal | PNG image + frozen tool inventory / text `"<tool_index> <x> <y>"` | goal + marker hit + valid tool placement 100; else 0 | 15 placements, 600 s | none | native `CreateLevelPush_Det-v0` | target/goal, valid placement count, step budget |
| Medium | Cannon: marker hits target then target reaches goal | same | goal + marker hit + >=2 valid tools 100; else 0 | 20 placements, 600 s | none | native `CreateLevelCannon_Det-v0` | native marker/goal, tool legality, minimum tools |
| Hard | Seesaw: redirect falling target to goal | same | goal + >=2 valid tools 100; else 0 | 30 placements, 600 s | none | native `CreateLevelSeesaw_Det-v0`; calibrated budget | extra tool-legality/minimum-tools validator |
| Expert | Chain: marker goal → target goal → final goal | same | all ordered events + final goal + >=2 valid tools 100; else 0 | 25 placements, 600 s | none | custom frozen `CreateLevelChainExam_Det-v0` JSON | event order verifier, target/goal, tool legality |

## Native settings
- Engine: native CREATE Gym environments (old gym API, `gym==0.15.3`, `pymunk==5.5.0`, `pygame==2.5.2`; installed in the sim image from the pinned upstream commit). The deterministic `_Det` level classes are used.
- Observation: the native rendered image (336x336 PNG) plus the frozen curated 19-tool inventory (`index`, `tool_id`, `type`, `label`, parameters), `steps_left` and `placed_tools`. No hidden level JSON, target/goal coordinates or validator internals are exposed.
- Actions: text `"<tool_index> <x> <y>"`, where `tool_index` selects an entry of the observed `tools` list and `x`,`y` are native CREATE normalized placement coordinates in [-1, 1]. The native `no_op` tool is included so the policy can wait without placing a tool.
- Curated tool profile `curated-v1`: 18 deterministic tools selected from the upstream `ToolGenerator` (ramps, trampolines, seesaws, cannons, fans, belts, boxes/balls, bucket/funnel) plus `no_op`; this is a deliberate benchmark deviation to freeze a small reproducible inventory (the upstream full train split has 939 tool variants). Parameter selection and order are fixed by the pinned create commit.
- Budgets: each experiment is calibrated against the pinned engine; the Push/Cannon/Seesaw/Chain reference controllers finish at steps 11/14/30/11 (limit 15/20/30/25). The proposed 15-step Seesaw suggestion was too small for the frozen inventory, so Hard is calibrated to 30 placements.
- Tool legality: the adapter uses the native CREATE placement steps and records `invalid_actions` (native rejected placements) and `blocked_actions` (overlap/collision); success requires zero invalid/blocked placements. A real tool placement is needed for the minimum-tool validator (`no_op` does not count).
- Expert Chain JSON: a frozen custom JSON level built on the native marker level schema with one `marker_sec_goals` entry, one `target_sec_goals` entry and the final goal. The adapter records the first step each event is completed and requires `marker_goal_step <= target_goal_step <= goal_hit_step`; this is verified in `metric_rules.py`, not inferred from the native terminated flag alone.
- Audit display: `adapter.frame()` returns the live native rendered arena (336x336 RGB); the audit video is recorded from these frames and never decides the grade.
- Network: use the restricted Harbor launch below.

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `create-push-easy-i01-standard` | `push-easy` | `CREATE-PushEasy` | 15 placements |
| `create-cannon-medium-i02-standard` | `cannon-medium` | `CREATE-CannonMedium` | 20 placements |
| `create-seesaw-hard-i03-standard` | `seesaw-hard` | `CREATE-SeesawHard` | 30 placements |
| `create-chain-expert-i04-standard` | `chain-expert` | `CREATE-ChainExpert` | 25 placements |

## Integration and review

All four exams select `coding`. A Python program reads structured state and PNGs and submits one choice per public GameClient call. No separate model observation transport, GUI, keyboard controls or viewer is exposed. The client is action-stepped. Waiting consumes wall time only. A health check precedes both session monitoring and agent startup. The server checks stale and illegal actions before stepping. The public step cap equals the configured exam budget.

Each task gives 100 for completing its objective and 0 otherwise. Native incremental rewards are summed separately. Rank by completion score, keeping equal scores tied. The shared `family_macro` reducer weights the four families equally in a complete suite. A partial run, missing evidence or infrastructure failure cannot establish a full-suite ranking.

Use the standard restricted launcher on Harbor 0.31.0. The upstream source template is rewritten during staging. The restricted Oracle receives only access to `sim` over the internal bridge. Simulator and verifier have no external access, and the independent grader reads sealed records. The separate offline comparison test is a development test, not part of grading.

```bash
RCB_LIMITS_ENFORCE=1 harbor run --game-suite create --standard --game-network restricted \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name create-check -y
```

### Native comparison

The [comparison](../../tests/native_create.py) ran a second environment directly from [the pinned CREATE source](https://github.com/clvrai/create/tree/8d180cbdca01f4561655b889e82325a387afbeb6). Initial state, selected inventory, per-step target and marker positions, placed-tool counts, 336x336 renders, reward increments and native termination matched all four calibration runs. No physics code or stepping frequency was changed. Upstream tests `episode_len > max_num_steps`, so setting it to budget minus one gives the stated number of placements.

These are exam variants. The 19-entry inventory limits choices versus the full training split and the high-resolution render replaces the 84x84 observation. Do not compare these scores directly with full-inventory runs. Push, Cannon and Chain require native marker contact in addition to the native target flag. Seesaw starts with the target enabled and no marker. Invalid indices and coordinates are rejected before physics. Overlap and collision failures inside CREATE consume a placement. The first goal closes the exam even if tool or subgoal checks fail. This is an explicit `policy_stop` unless native Gym already returned done. The reference runs ended at Push 11 (return 11.01), Cannon 14 (10.94), Seesaw 30 (10.10, native done) and Chain 11 (14.51).

## Demo

Per-exam interface demos (committed; one per exam):

- [CREATE-PushEasy](demo-push-easy.md) — Guide the target ball to the goal in the native CREATE Push level using the frozen tool inventory.
- [CREATE-CannonMedium](demo-cannon-medium.md) — Use the available tools to make the target ball reach the goal in the native CREATE Cannon level.
- [CREATE-SeesawHard](demo-seesaw-hard.md) — Redirect the falling target in the native CREATE Seesaw level to the goal using at least two tools.
- [CREATE-ChainExpert](demo-chain-expert.md) — Solve the hidden multi-stage CREATE Chain level in the required event order.

[Isolated Harbor run and regrade results](VALIDATION.md)
