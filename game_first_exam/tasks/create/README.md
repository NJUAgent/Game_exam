# CREATE

Version 0.3.1 runs [clvrai/create at 8d180cb](https://github.com/clvrai/create/tree/8d180cbdca01f4561655b889e82325a387afbeb6) with Gym 0.15.3, Pymunk 5.5.0 and pygame 2.5.2. The original checkout provides the physics, tool generator, assets, split and three deterministic levels. Chain is a custom level registered through CREATE's JSON API.

| Exam and interface demo | Native ID | Seed | Objective |
|---|---|---:|---|
| [Push](demo-push-easy.md) | `CreateLevelPush_Det-v0` | 0 | Native goal after target motion |
| [Cannon](demo-cannon-medium.md) | `CreateLevelCannon_Det-v0` | 1 | Native goal, with marker contact required by this level |
| [Seesaw](demo-seesaw-hard.md) | `CreateLevelSeesaw_Det-v0` | 2 | Native goal, optional secondary target bonus |
| [Chain](demo-chain-expert.md) | `CreateLevelChainExam_Det-v0` | 3 | Marker subgoal, target subgoal and native goal in order |

## Native behavior

- [CreateGameSettings](https://github.com/clvrai/create/blob/8d180cbdca01f4561655b889e82325a387afbeb6/create_game/settings.py) uses the default `full_clean` train split and samples 40 inventory slots at reset. [gen_action_set](https://github.com/clvrai/create/blob/8d180cbdca01f4561655b889e82325a387afbeb6/create_game/create_action_set.py) uses global NumPy to sample without replacement, then puts `no_op` at index 0. Seed Python and NumPy before construction and reset, including the engine seed. The initial fingerprint binds the actual ordered tool IDs and starting geometry. The old handpicked catalog is gone.
- Each public observation contains the actual 84x84 RGB array returned by `reset` or `step`, encoded losslessly as PNG. The public tool descriptors come from CREATE's sampled inventory and tool list. The 1024x1024 `rgb_array_high` render goes only to the recorder. [BaseEnv.render](https://github.com/clvrai/create/blob/8d180cbdca01f4561655b889e82325a387afbeb6/create_game/base_env.py) mirrors the horizontal axis with `fliplr`. Positive x appears to the left and positive y upwards.
- The coding interface accepts one inventory index and two decimal coordinates as a string. Each accepted action advances the native 40 physics ticks, including a wait. Malformed strings, stale steps and unknown indices are rejected before physics. [CREATE.step](https://github.com/clvrai/create/blob/8d180cbdca01f4561655b889e82325a387afbeb6/create_game/create_game.py) clips coordinates to [-1, 1]. Overlap, collision or invalid placement in the engine incurs its native -0.01 adjustment to the step reward, with no separate exam penalty.
- We retain the native `done` and every reward after first contact with the permanent goal. The default `max_num_steps=30` check is strict (`episode_len > 30`), so the last possible action is decision 31. There is no additional service step cap. The 600-second wall clock still seals the current state on cutoff.

## Scoring and aggregation

The adapter records native incremental rewards and the first observed step of each event. Push, Cannon and Seesaw earn 100 for the engine's `goal_hit` and 0 otherwise. In marker levels [the upstream marker class](https://github.com/clvrai/create/blob/8d180cbdca01f4561655b889e82325a387afbeb6/create_game/levels/create_game_marker.py) checks movement and the level's own `marker_must_hit` flag. Only Cannon enables it here. Seesaw starts with the target enabled. No exam adds a contact test, minimum placement count or veto for an earlier failed placement.

Chain adds one marker and one target subgoal. It earns 100 only if all three first events occurred and `marker_goal_step <= target_goal_step <= goal_hit_step`. Otherwise it earns 0. This order is evaluated at decision boundaries, so tied steps count. The separate verifier checks the sealed event flags, order, steps, sums and native ending. It does not simulate a second physics run during grading.

Rank by mean completion score within each family, then average the four families equally for a complete suite. Equal scores tie. Missing evidence or infrastructure failures do not establish a ranking. Native return is reported separately. Version 0.3.0 changes the available actions, player image, score criteria and episode lengths. Compare results only within the same version.

## Running

All four tasks select `coding`. A Python controller uses GameClient to query the image and tool metadata and submit placements. No viewer, screen interaction or direct-model observation template is configured. The default restricted Harbor launcher stages a private task with internal simulator access only for Oracle. Setup and separate verification have no egress. A simulator health check precedes agent and monitor startup.

See [validation and reproduction](VALIDATION.md) for the offline checks, Harbor commands and version-specific results.

## Sealed evidence in suite 0.3.1

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py create` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
