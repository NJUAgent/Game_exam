# StarDojo-Lite

The `stardojo-lite` evaluation suite **1.6.0** contains all 100 tasks from the five upstream Lite YAML files. Each task has one frozen starting instance and runs in Game Exam's standard mode. Select the full suite for a complete StarDojo-Lite score.

## Supported interface

All 100 tasks declare `coding` in `metadata.agent_instructions.by_type`. A program can inspect a frame and send one command at a time or run a feedback loop. The standard `game-standard/2.2` contract uses the shared client, server, independent grader and GameRecords. The [registry](../../../configs/game_benchmarks.toml) points to the StarDojo instance schema and the shared `client_exam.py` contract. The game-specific code handles SMAPI, save setup, command dispatch, observation filtering and validation of native completion.

| Agent type | Decision and reason |
|---|---|
| `coding` | Supported. The program reads structured fields and a PNG through `GameClient`, then submits parameterized text such as `move DX DY` or `menu_click X Y` via `step`. |
| `direct_llm`, `direct_vlm` | The [registered variants](../../../configs/game_agents.toml) require enumerated actions and their own text or image profile. StarDojo uses `local-rgb-v3` and text commands with arguments. |
| `cua`, `cua_viewer` | Both require a continuously running canvas. The farmer's world pauses between commands. Clicks go through the game service. |

## Scoring and limits

| Upstream difficulty | Tasks | Accepted actions per task | Agent wall clock per task |
|---|---:|---:|---:|
| Easy | 56 | 30 | 900 s |
| Medium | 27 | 50 | 900 s |
| Hard | 17 | 200 | 900 s |

The counts follow the upstream [Lite difficulty settings](https://github.com/StarDojo2025/stardojo/blob/e251401cf1e84ba07cbfa08283a7aba52290e578/env/llm_env_multi_tasks_parallel.py#L312-L319). The upstream runner counts a planning turn after executing its selected skills. Game Exam counts each accepted public command, so a multi-command loop consumes multiple steps. The 900-second deadline is a Game Exam limit. There is no automatic in-episode restart after an environment fault.

Each task's [suite entry](../../../configs/game_suites/stardojo-lite.toml) points to its task directory. The per-task README records both limits. The verifier's `instance.json` declares `difficulty` and `max_steps`, and `task.toml` declares the Harbor agent timeout.

- **1 point** when the upstream task evaluator registers completion. Completion on the last allowed action earns 1 point.
- **0 points** for a valid episode that stops without completion, including an agent exit, action-limit stop or wall-clock stop. Native progress quantities are recorded for review.
- An environment, infrastructure or evidence failure is unscored. Keep its evidence and replace an invalid attempt from the same frozen start. Use one valid attempt for each task.

The verifier checks progress against the frozen entry for the episode. Reaching or exceeding the target counts, including a multi-item craft or a whole-stack sale. The location and sleep evaluators report a 0/1 event flag. Friendship uses the current point total. The quest cancellation counter measures the net reduction in quests and can be negative. Before the first action, reported progress is zero.

As of 1.5.1, disagreement between progress, success, native termination or reward invalidates the evidence. The verifier awards no score for that attempt. This consistency check does not replay the trajectory or change the game's completion rules.

The simple average across the 100 tasks is the pass rate. GameRecords also reports the framework's complete family macro score, the unweighted mean of the success rates for combat (12 tasks), crafting (14), exploration (28), farming (21) and social (25). For example, completing only the 14 crafting tasks gives a 14% pass rate and a 20% family macro score. The primary metric is native success, already in [0, 1]. There is no time or action tie-break.

Compare complete family macro scores under the same evaluation conditions. Select the full 100-task plan and require 100 valid results and complete audit evidence for publication. A subset may be complete relative to its own plan. Missing or invalid results suppress the planned macro and duplicate attempts are rejected. Observed averages alone do not establish full coverage.

The agent has one episode with no reset. Each accepted public command uses one action even if the game does not change. Reading an observation or the spec is free of action cost. The game pauses between commands. Harbor waits for the simulator to start before the agent runs. The simulator allows up to 180 seconds for the SMAPI title screen on cold starts. Its readiness check also covers loading the save and preparing the task. The 900-second agent limit includes planning, tool execution and any waiting during that session. The service countdown starts at the first observation or accepted command. Under Harbor 0.31.0, the public client also caps `time_left_s` using the session monitor when available. A late first observation cannot extend the Harbor deadline.

## Prepare licensed assets

Provide a licensed Linux Stardew Valley **1.6.15 build 24356** installation with **SMAPI 4.5.2**. The tested Steam depot is `413153`, manifest `6005910083361727734`. The simulator starts without a Steam client or account login. Game files and the compiled mod are kept outside the repository.

Use the .NET 6 SDK and a private Docker daemon available only to licensed operators. From the repository root, build the mod in a fresh directory and create the local image on the same daemon used for Harbor. The script checks the core game and SMAPI hashes and excludes saves, logs and other installed mods. Rebuild after changing the game or mod. Static checks need no licensed files.

```bash
python scripts/prepare_stardojo_assets.py /path/to/stardew-with-smapi /new/path/to/stardojo-assets --build-image
harbor run --game-suite stardojo-lite --standard --game-agent-type coding --list
```

Only the simulator Dockerfile copies the assets from `localhost/stardojo-assets:1.6.15.24356-smapi4.5.2-mod1.0.1`. The simulator runs from private episode files. Keep both images, their build caches and the asset tree private. Never publish them. Version 1.6.0 removes the legacy `RCB_STARDOJO_ASSETS` host mount to satisfy restricted Compose validation.

## Run and verify

For a single scripted control without a model, use the bundled wood-fence trace. Use different job names for repeats. For the full evaluation select an authorized coding profile and allow only its model endpoint.

```bash
export RCB_LIMITS_ENFORCE=1
harbor run -p game_first_exam/tasks/stardojo/stardojo-crafting-01-craft-1-wood-fence-standard \
  --game-network restricted --game-agent-type coding -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name stardojo-wood-control
harbor run --game-suite stardojo-lite --standard --game-agent-type coding \
  --game-network restricted -c configs/harbor/codex-deepseek.json \
  --allow-agent-host api.deepseek.com --plugin game_harbor:GameRecords --job-name stardojo-lite
```

## Evaluation isolation

Use the Game Exam launcher in restricted mode. The source `task.toml` follows the common staging convention (`network_mode = "public"`). The launcher rewrites the **prepared** task for offline setup, an agent allowlist containing `sim` plus any explicitly approved provider, and a separate offline verifier. Running a raw source task outside this preparation does not establish isolation. Keep web search, connectors and remote tools disabled in the model profile.

The main container has 2 CPUs, 2 GiB RAM, 256 processes/threads and a 3 GiB writable budget. The simulator has 3 CPUs, 3 GiB RAM and 256 processes/threads. Both the monitor and the agent wait for simulator health. The monitor is offline. The verifier seals the monitor record, stops the agent and collects the simulator's trusted final record. Check monitoring coverage, enforcement, limits and evidence separately from the task score.

The reference traces and frozen starts are public repository material for reproduction. Keep them out of the agent's image, mounts and prompt. A fixed public suite can still be familiar from pretraining or prior runs.

## Version and player documentation

Suite **1.6.0** retains the 1.5.1 observation profile `local-rgb-v3` and StarDojoMod **1.0.1**. A mismatched mod manifest stops startup. Keep results separate from 1.4.0 (`local-rgb-v2`) and earlier runs. The player documentation and menu behavior changed. The task catalog, time and step budgets, and native scoring rules are unchanged.

Each instruction gives the goal, a gameplay caution, a read-only client example and a search term for the [shared player manual](../../benchmarks/stardojo/game_manual.md). The agent image copies only the public client, its connection helper and the manual at `/app/game_manual.md` (mode `0444`). The static manual explains controls and visible feedback. It contains no per-episode setup, hidden progress, NPC locations, reference moves or click coordinates.

Opening the map reports `current_menu.type = "Map"`. Movement while it is open consumes one step without walking. Close it with `exit_menu`. With a compatible tool selected, `attach_item SLOT` can return a previous attachment and `unattach_item` returns the removed item to the inventory. Leave an empty slot for removal. Incompatible items and a full pack on removal leave the inventory unchanged.

## Agent interface and evidence

Harbor's native coding agent uses `/app/game_client.py`. Each observation contains the original 1280 × 720 game screen, player and inventory information, nearby tiles and the current menu. The task instructions define the public actions, coordinates, menu selection and stopping conditions. The vanilla mine elevator, carpenter, livestock, journal, bulletin board, kitchen, geode and letter menu handlers receive screen clicks through the standard interface. Task setup, world state and the native evaluator stay inside the simulator. SMAPI communicates over a Unix-domain socket in the simulator's private episode directory. The public service accepts the declared game commands and returns selected observation fields. Local tile labels exclude internal map properties, warp destinations and placement checks. NPC names exclude exact friendship and interaction flags. Dialogue responses carry their displayed text.

## Native behavior and differences from upstream

The simulator launches the licensed game through SMAPI, with native rendering in Xvfb. It uses the five Lite evaluators from [StarDojo e251401](https://github.com/StarDojo2025/stardojo/tree/e251401cf1e84ba07cbfa08283a7aba52290e578/env/tasks). The adapter primes the evaluator on the initial frame to measure changes from the start, then checks each accepted action. It maps upstream `completed` to the binary terminal reward. The upstream multi-task wrapper's placeholder step reward is unused. The native game handles movement, items, combat and time. A command has variable duration in the engine. For example, `wait` resumes play for roughly one second. No fixed tick count per action is assumed.

The integration builds the upstream 1.0.0 mod with the missing `testUtils` dependency from [SPIKE](../../benchmarks/stardojo/vendor/SOURCE.json) and the following 1.0.1 changes. It replaces the upstream transport with a private socket, limits the public view, supports native menus and inventory attachments, and waits for transitions to settle before taking a frame. These changes affect what the agent can see and control. They do not replace the game's physics or the Lite objectives. The instance seed 0 identifies a fixed setup. The initial fingerprint binds the upstream save bytes, setup commands and supported engine build. Native randomness can vary a replay. The simulator keeps native scoring rules. It supplies the progression data required by story and Joja evaluators, and omits quests the game has marked for removal after reward collection. Before pausing for an observation, it allows an in-progress native location change to settle. A transition that exceeds the bounded wait produces an environment error with the relevant state in the mod log.

## Artifacts

The simulator records the starting screen and one frame for each accepted action in the native 2D `replay.mp4` at 6 fps. Playback time reflects the number of snapshots, independent of game time and wall time. Harbor collects `episode.jsonl`, `recording.json`, `final.json`, `stardojo-game.log` and `stardojo-mod.log`. The separate verifier reads sealed simulator evidence. Bundled reference traces in `solution/` are for evaluator checks.

Source revisions and licenses are recorded in [vendor/SOURCE.json](../../benchmarks/stardojo/vendor/SOURCE.json). See the [Game Exam framework](../../../docs/game_framework.md) for runner and reporting details.
