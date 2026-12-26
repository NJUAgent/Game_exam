# QQSpeed six-car racing

This development suite evaluates how a coding agent learns a two-lap race against five interacting native AI cars. Each course starts a separate 1,800-second development session. All practice, optimization and uploads share the session clock. A fresh simulation then runs the last accepted submission once.

## Harbor 0.31.0 and suite 1.4.0

| Task | Entry | Practice | Official |
| --- | --- | --- | --- |
| `qqspeed-city-i01-standard` | `coding` | City 11, slot 4 of 6 | One sealed two-lap race |
| `qqspeed-egypt-i01-standard` | `coding` | Pharaoh Pyramid, slot 4 of 6 | One sealed two-lap race |

Both tasks require a coding workspace and a program upload. The agent can use any installed tools to inspect the 420 × 420 outline and 960 × 540 HUD, collect practice observations, optimize inputs and submit a tape or QuickJS driver. Decisions inside a frozen driver can depend on a 480 × 270 view at the same tick. The world waits while actions are chosen. The 1,800-second session budget keeps running. It starts at Harbor’s AGENT_START event, before the agent call and the switch to its execution network. Hook delivery and network setup can therefore consume part of the window. AGENT_END closes the session even on an early exit. After collection the agent cannot intervene in the independent 900-second execution window.

The current `direct_llm` and `direct_vlm` entries expect a live step interface and dedicated prompts. Neither can supply the frozen program. The `cua` and `cua_viewer` entries require an operable desktop or viewer session. A screenshot and a post-race viewer do not satisfy that requirement. Oracle and nop are deterministic harness checks. Neither adds an agent type.

### Integration boundaries

- The registry owns the label, schema and trusted host contract. The standard instance validator checks the frozen profile. Its low-level `text` schema describes the decimal representation of one mask at `Adapter.step`. The public Python practice client uses integer masks. The effective Exam interface is `qqspeed-program/1.0` with `submit` as the scored operation. The driver uses 60 inputs/s and can queue 1–512 masks.
- Shared connection readiness, instruction selection, network staging, GameDocker, monitor, collection validation, grading, reducers and GameRecords are reused. The program client and service add resettable practice, atomic upload receipts, an irreversible seal and a fresh run. The generic one-episode client cannot express that lifecycle. The launcher reads optional `JOB_PLUGIN` and `REQUIRES_RESTRICTED` from trusted host contracts. The clock plugin delivers Harbor agent events to the simulator and renders recorded data after the job. No agent-supplied plugin path is read from a task.
- Use the suite launcher with `--game-network restricted` (the default). The source template's `public` field is rewritten by shared staging before launch. Public selection is rejected. For prepared jobs retain the network and instruction guards and pass the clock plugin. Setup and the separate verifier have no network. The agent can reach `sim` and the configured model endpoint where required. The simulator is on the private game network. It has the engine and the private trajectory. Main receives the client and connection helper, and has no simulator volume or GPU.
- Main and simulator each have 2 CPUs, 4 GiB RAM and 256 processes/threads. Main has a 2 GiB writable-file budget. The simulator GPU budget is 4 GiB. The trusted monitor uses host PID and cgroup visibility and SYS_PTRACE, no network, 0.5 CPU, 256 MiB RAM and 64 processes. The task lists the monitor hook first as required by the shared template. Harbor 0.31 collects in two passes. It runs the main hook, downloads main artifacts and requests a stop of main. It then requests the monitor seal, signals the simulator and collects both sidecars. Hook execution is best effort. Inspect the seal and final evidence before accepting a score. Use `RCB_LIMITS_ENFORCE=1` for enforcement and check the actual verifier resource report. The session monitor covers development. The official run occurs after its seal and has separate execution limits.
- Ranking checks the original task digest, reconstructs the restricted copy with the recorded instruction identity and compares it to Harbor's frozen digest. A different source, added prompt, repeated trial, mismatched course set, incomplete evidence or resource violation invalidates the comparison. Preserve both prepared copies and raw Harbor records. Scores on the 0–100 scale are benchmark points. Upstream supplies race time, progress, place and terminal conditions, without a scalar training reward. Recorded step return is zero. Family macro is diagnostic. It does not select the leaderboard winner.

### Independent upstream comparison

The source and dependency lock are at the revision in [SOURCE.json](SOURCE.json). In that checkout run `npm ci` and `node build.mjs` under `qq-speed/`. The build bundles the original Three.js scene, tracks and assets. Compare its SHA-256 with the pinned demo before racing. On a trusted host with Playwright and NVIDIA Vulkan, pass the independently built HTML and one or more completed, non-faulting race directories.

```sh
python game_first_exam/benchmarks/qqspeed/compare_upstream.py \
  "$UPSTREAM/qq-speed/dist/index.html" "$TRIAL/artifacts/data"
```

The control page runs no benchmark bridge or submitted script. It loads the original game, sets the matching map and profile, freezes the browser scheduler and feeds key transitions through `src/input.js`. It invokes `Game.step` from `src/main.js` with fixed time and native camera updates. The independent run checks the grid and the 29 player fields, race clock, recovery edges, five rivals, six standings, first finish and terminal flags at every tick. At tick zero AI world poses have not been assigned upstream. Compare logical AI fields there and include world poses from tick one. This is a state comparison. Timestamped visual effects and pixel timing are outside the equality check.

Compared to interactive play, the adapter fixes the map, speed mode, two laps, skill, skin, low graphics preset, seed and grid. It disables menus, pause and camera shortcuts, hides keyboard and touch hints, initializes the opponents' visible poses, and adds an outline. Wall-clock animation is replaced with a 60 Hz input clock. Each frame still advances two native 120 Hz physics steps. Rendering is on demand and preserves the simulation random stream. `src/vehicle.js`, `src/ai.js` and the engine handle driving, boosts, AI, collision and progress. The adapter ends at the player's finish, the native grace cutoff or its own 300-second race limit. It skips the post-finish animation. A driver failure or execution deadline can also end the evaluation. These changes and the custom score define this Exam's comparison conditions.

## Runtime and verdicts in 1.3.1

All three browser images install libatomic1 before invoking Playwright. The sandbox announces that QuickJS is ready before reading a submission. A failed trusted startup invalidates the trial and excludes it from ranking. An exception in the submitted program remains a driver error. In a multiplayer race a trusted startup failure aborts the heat.

On a single input, finishing takes priority over native grace expiry, then the input budget. The grader checks the native accumulated clock against the frame count and uses it for the grace comparison. The official watchdog checks the 900-second limit before starting each batch, including after driver computation. A batch admitted at the deadline completes and its terminal outcome counts.

## Scoring change in 1.3.0

Use this version for time-based comparisons. Older scores include AI place. Keep their task digests, receipts and raw records separate. The native race still includes five opponents, collisions and the first finisher's grace period. The position shown in the HUD and saved in `place` is descriptive only. Compare agents on the same course and suite version. The separate [four-agent series](../qqspeed_arena/ARENA.md) has its own ranking and does not enter this suite's family macro.

## Lossless capture

The simulator captures the full 960 × 540 Chromium surface with speed-optimized PNG compression. The same native HUD and Pillow resize to 480 × 270 are used for practice and official drivers. PNG file size and byte hashes may differ. Compare decoded pixels with CSS animation timing held fixed. The driver sandbox maps channel values 0–255 to character codes 1–256 in one pass. The 900-second wall limit, 45-second process CPU limit and 10 ms callback limit remain unchanged.

## GPU practice and racing

The simulator needs an NVIDIA Vulkan driver, Docker Compose device reservations and the NVIDIA Container Toolkit with graphics support. Set `QQSPEED_DEVICE` to the assigned GPU index (default 0). Chromium must report NVIDIA Vulkan in both phases. A software fallback or changed backend fails validation. The agent container has no GPU. Use one fixed device per trial and control concurrency on shared hosts.

Choose practice operations through `GameClient` during the same 1,800-second window.

- `run_actions(masks)` starts a fresh tape, executes at the original timestep without pixel capture and returns the terminal observation. Zero padding, native grace, end conditions and scoring are identical to the official run. The browser processes up to 2,048 inputs per internal call and sends a single snapshot per chunk. The service checks the clock between chunks and before returning. The previous upload stays sealed in simulator storage until the next accepted submission.
- `reset()` starts a clean visual session. Use `step(...)` and `observe()` for debugging. After a tape-only practice the caller must reset before stepping or requesting pixels. This keeps effects from the previous episode out of visual practice.
- `run(directory)` runs a driver on a new page with the same 480 × 270 image pipeline as the official race. Each requested view costs wall time. The 900-second execution watchdog is unchanged, separate from the 1,800-second development clock. The watchdog is recorded as `timing.failure = wall_timeout` with the existing policy_error terminal code.

Practice requests are serialized. Submit a fallback before long runs. Closing the requesting connection interrupts a practice run at the next batch or driver exchange. Start a fresh practice with reset() or run() after an interruption. Official execution is independent of this socket.

The simulator logs request durations in `practice.jsonl`. Each row gives cumulative image count and subsystem times **within its episode**. Difference consecutive rows before aggregating. `final.json` records the official backend, image count, rendering and capture time, step time and driver exchange time. These timings exclude some overhead and need not sum to total elapsed time. Ranking uses in-game ticks only. Do not compare pixel hashes across software and GPU releases.

## Reproduce

Use this repository's Harbor installation and Docker setup. For host MP4 encoding, install Playwright 1.66.0, its matching Chromium headless shell, CJK fonts and imageio-ffmpeg. Choose QQSPEED_GPU=1 on a trusted recording host with Vulkan support. This setting only affects rendering after the race.

```sh
python -m pip install playwright==1.66.0 imageio-ffmpeg
python -m playwright install --with-deps --only-shell chromium
harbor run --game-suite qqspeed --standard --for-agent-type coding --list
QQSPEED_GPU=1 harbor run --game-suite qqspeed --standard --for-agent-type coding \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
harbor run --game-suite qqspeed --standard --for-agent-type coding \
  -c configs/harbor/nop.json --plugin game_harbor:GameRecords -y
```

Select one course with `--family city` or `--family egypt`. The suite entry point adds `--plugin qqspeed_clock:QQSpeedClock`. Pass it explicitly if invoking an already prepared job via plain Harbor. Keep attempts at one and retries at zero. The plugin rejects regrading. The reference solution uploads an offline calibration tape generated with access to engine internals. Use it to check reproducibility only. Keep it out of model trials.

## Upstream and isolation

[Source at the pinned revision](https://github.com/riba2534/claude-opus-5-5-demo/tree/54adc1fb64155f9dd7c1c90ecae7b8185ac540b8/qq-speed) and [single-file demo](https://claude-opus-5-5-qqfeiche3d.pages.dev/). The simulator build verifies SHA-256 `8765c7eee4cd33e00fa4265d22b1e961852189dffdf27ecb42f76148a3934eff`. If the website changes, restore the matching build or review and version a new instance. Keep the upstream bundle out of the agent and the Git tree. Upstream package metadata declares ISC and private. Check redistribution rights before publishing self-contained HTML replays, which embed the bundle.

- `instance_schema.py` binds course, seed, versions and starting fingerprint. `bridge.js` fixes the clock and random stream, initializes the grid and advances the original speed mode at 60 inputs/s. The player starts fourth. Native steering, collisions, catch-up, AI decisions and the 10-second leader grace period remain active. Different driving can change the opponents' trajectories.
- `game_client.py` reaches `practice.py` through HTTP. The public interface exposes a course outline, native HUD images, session metadata and terminal results. Practice can restart repeatedly. R recovers the car without restarting the race clock. Use the task instructions for key masks and driver inputs.
- `program.py` accepts a tape or QuickJS driver with optional parameters and tape. `sandbox.py` runs callbacks in a resource-limited subprocess without host bindings. The most recent accepted version is kept in simulator storage. An invalid upload cannot replace it. Early locking closes practice.
- Harbor stops the agent and signals collection. `race.py` opens a new simulator, checks the grid fingerprint and records an exclusive start marker. No public request starts an official race. The separate offline verifier checks hashes, tick order, all six standings, recovery events, finish and progress against the trusted recording. It never executes the driver. This trusts simulator isolation and collection integrity.
- `replay.py` and `player.js` render one recorded race with upstream WebGL models and HUD. Opponents are recorded at the same tick as the player. No cross-run overlays or item races are enabled.

## Ranking and evidence

All finishers outrank all nonfinishers. The shortest two-lap time wins. Equal finish ticks tie regardless of AI place. Finishers get `100 − race_ticks / 1800` (equivalently `100 − finish_time_s / 30`). The 181 countdown inputs are excluded. The race stops at player finish, leader grace expiry or 18,000 timed inputs. A nonfinisher gets 40 times final net two-lap progress, floored to millionths and clamped to [0, 0.999999]. No submission earns zero. Binary success means finishing. The per-task `primary_score` and the GameRecords family macro remain diagnostic metrics.

For the cross-agent leaderboard, pass complete, trusted Harbor jobs from the same suite revision and identical course sets. The command checks frozen tasks, game records, monitoring, retry limits and the scoring contract. Use an unused CSV path. Keep raw jobs and their prepared tasks accessible to the reviewer.

```sh
python scripts/rank_qqspeed.py A=/jobs/agent-a B=/jobs/agent-b --csv ranks.csv
```

Rank by most completed courses, then fewest total timed inputs on finished courses, then greatest total net progress on unfinished courses. Equal keys share a rank. On one course this reduces to finish status, time for finishers and net progress for nonfinishers. Neither AI place nor the order of labels breaks a tie.

Each valid race with an accepted submission exports artifacts/data with final.json, sealed.json, road.json, race.jsonl.gz, demo.html and recording.json. In an offline WebGL browser use Space to pause, C to change camera and the slider to seek. The host plugin encodes silent 720p video at 30 fps. A failed encode leaves the simulation result intact. Inspect video-error.txt and rerun only the renderer against the existing demo.

```sh
python game_first_exam/benchmarks/qqspeed/replay.py /path/to/artifacts/data --video --gpu
python ci_checks/check-games.py
docker build -f game_first_exam/tests/envs/qqspeed.Dockerfile -t game-tests:qqspeed .
docker run --rm --network none --gpus device=0 -v "$PWD:/repo:ro" game-tests:qqspeed bash game_first_exam/tests/run.sh qqspeed
```

Hosted CPU-only CI runs the contract subset via `bash game_first_exam/tests/run.sh qqspeed --cpu-contracts`. Run the full GPU command above before evaluating agents. If using an allowlisted external provider, configure its hostname via Harbor agent `extra_allowed_hosts`.

To regenerate the HTML from the raw recording, set QQSPEED_HTML to the verified file, install the simulator dependencies, include game_first_exam/runtime on PYTHONPATH and omit --video. Playback uses recorded poses. Camera smoothing and transient particles can vary after seeking. The recording, score and opponents are unchanged.
