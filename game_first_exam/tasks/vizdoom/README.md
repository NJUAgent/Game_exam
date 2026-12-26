# ViZDoom standard integration

The evaluation suite `vizdoom` contains eleven single-player tasks. The smoke suite
`vizdoom-smoke` runs Basic and My Way Home. Deathmatch is the native single-player
scenario against monsters. There is no multiplayer ranking.

## Engine and interface

The simulator calls ViZDoom 1.3.2 in synchronous PLAYER mode with the bundled
Freedoom 2 IWAD. [SOURCE.json](../../benchmarks/vizdoom/SOURCE.json) pins the upstream
commit and Linux x86-64 CPython 3.12 wheel. Each frozen instance pins its seed, scenario
configuration, WAD and shared assets. The adapter checks the engine settings and asset
hashes. Movement, damage, rewards, death and native timeouts come from the engine.

Every task selects `coding` via `metadata.agent_instructions.by_type`. Read
`instruction.md` and use the public Python client. The profile `vizdoom-native-player-v3`
pairs a 320×240 first-person RGB PNG with the scenario's configured player variables.
`spec()["game_variable_names"]` lists their keys. Basic Notifications also provides
the latest in-game message. The adapter converts planar RGB to interleaved RGB without
rescaling. No coordinates, depth, map geometry, object labels or reward field are added
to the live observation. The terminal observation can have no frame.

The shared standard transport handles requests and step checks. A thin client wrapper
encodes the selected buttons, a positive integer `tics` (default 1) and optional native
Deathmatch axis deltas. An action holds its inputs for the requested number of tics
and returns only the last observation. Reading the screen spends no tics. These
image-based, variable-duration actions fall outside both direct agents' current
enumerated interfaces. The two CUA templates require a continuously running canvas.

One session lasts up to 600 wall-clock seconds, including startup, planning, waiting
and execution. There is no reset. A game second is 35 tics. The simulator extends
the shared session to check the deadline and collection signal inside a long action.
The trusted ledger records requested and executed tics separately.

| Native cap (tics) | Scenarios |
| --- | --- |
| 300 | Basic, Basic Notifications, Predict Position |
| 2100 | My Way Home, Deadly Corridor, Defend the Center, Health Gathering, Health Gathering Supreme |
| 4200 | Deathmatch |
| No native cap | Defend the Line, Take Cover |

## Scoring

The separate offline verifier checks the sealed simulator record, native objective
evidence, action durations and normalized score. Each result keeps the original
`return`, `native_metrics` and a higher-is-better `score_0_100`.

| Scenarios | Points |
| --- | --- |
| Basic, Basic Notifications, Predict Position, My Way Home, Deadly Corridor | 100 for native objective completion, otherwise 0 |
| Health Gathering, Health Gathering Supreme | `100 * clip(return / 2100, 0, 1)` |
| Defend the Center, Defend the Line, Deathmatch, Take Cover | `100 * R / (R + (7/3) * B)` where `R = max(0, return)` |

A return equal to the fixed reference mean `B` earns 30 points. Higher returns
approach 100. The references for Defend the Center (4.90), Defend the Line (17.60)
and Deathmatch (6.40) each use 20 DeepSeek Flash high episodes, seeds 75101–75120.
Take Cover (650.35) uses 20 scripted episodes, seeds 74301–74320, switching between
left and right every 57 tics.

Use `benchmarks.vizdoom.macro_primary_score` in `game-report/summary.json` for the
complete evaluation. Average within each family, then give all eleven families equal
weight. Equal scores tie. The objective completion rate counts only the five objective
families. The six score-only families have no binary result. Valid failures count.
Missing or invalid trials leave the planned macro unavailable. The observed mean
and smoke or filtered runs are diagnostic only.

## Running

Use Harbor 0.31.0 with the repository's Game Exam integration. Select restricted
networking. Staging narrows the source allowlist to the trial's simulator, renders
the offline instruction and isolates the verifier. The harness controls any model
API access. The monitor records the agent limits (1 CPU, 1 GiB RAM, 256 processes
and threads, 2 GiB writable disk, no GPU) independently of the simulator.

```bash
python ci_checks/check-games.py
harbor run --game-suite vizdoom --standard --list
harbor run --game-suite vizdoom --standard --family basic --game-network restricted -c configs/harbor/codex-deepseek.json --show-instruction
RCB_LIMITS_ENFORCE=1 harbor run --game-suite vizdoom --standard --family basic --game-agent-type coding --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords
```

Omit `--family basic` to check all eleven tasks. Use `configs/harbor/nop.json` for
an idle run. Oracle and nop check the harness without calling a model.
Each trial saves the action log and final record in `artifacts/data/`. The live MP4
contains the initial image and available post-action images. Its last PNG preserves
the last real frame. Video playback speed does not measure game time.
