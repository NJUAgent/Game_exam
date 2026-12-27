# Driftline · visual time trial

Each course has a coding session and one independent official race. This is a Game Exam protocol built on [Driftline](https://github.com/bborbe/driftline/tree/efeedc54cfc58c968c4d9ada6fef8aacdbcb690f).

## Frozen settings

| Track | Gates | Reference finish after GO | Nominal route |
|---|---:|---:|---:|
| Crossover | 4 | 53,290 ms | 837,886 mm |
| Showcase | 7 | 82,250 ms | 1,522,566 mm |

The two action fixtures under the task solutions were recorded with the upstream test autopilot. They are for oracle validation only. Both preserve the native engine, resolved map, handling, effects, directional gate tests, manual and automatic recovery and finish timer. No AI opponent or randomized car is added. The client never receives the tracks, native source, oracle files, race evidence, pose, velocity, progress or gates as data. The root of the agent image contains only the public client and readiness helper from our files layers. The source retains the standard CI allowlist. Restricted staging narrows this to the sim service with a separate model route only when Harbor grants one.

## Interaction and visible information

| Exam | Entry | Practice | Submission |
|---|---|---|---|
| Crossover | `coding` | 720 × 540 outline, 960 × 540 native chase view, optional reset | Frozen controls or QuickJS driver |
| Showcase | `coding` | Same interface, different course and medal times | Same two formats |

The agent implements, tests and submits a program. The official lap runs after the agent stops. A direct text or image agent supplies individual actions and cannot perform this submission protocol. Neither task exposes a desktop or continuously running input surface for CUA or a viewer. A client image does not imply a direct-VLM interface. The typed entry is selected with `--for-agent-type coding`. Oracle and nop are regression controls.

`native-webgl2-hud-960x540-v2` uses the pinned game's own `createView`, track environment and assets, chase controller, `initRace` HUD, start board and gold pace ghost with tags. Each new session starts without a personal best. A full browser screenshot includes DOM overlays, speedometer, timer, splits, checkpoints, medals and recovery feedback. Read-only calls at a tick reuse identical pixels. The race service never exposes the browser, ghost samples, poses or engine files to the client. No legacy approximate observation mode is offered. Do not pool scores with the old 240 × 136 profile.

The controlled browser replaces the interactive menu, input devices, pause, free camera, audio and real-time event loop with a fixed single-lap session. It uses Chromium 160.0.8195.19, Three.js 0.186.1, upstream WebGL2 fallback and the built-in Low preset on an NVIDIA GPU through ANGLE Vulkan. Low disables shadows, postprocessing and reflections and uses a quarter particle budget. Physics, ghost and camera advance every 10 ms of simulation. The scene is drawn on demand, so transient effects can differ from a continuously rendered High-preset browser. The native browser state is checked against the authoritative Node state at each requested image. Rendering does not advance the official clock.

Manual practice reads return the current tick, including after a single step. Drivers receive GO, then may choose any ticks via `wantsFrame(tick)`. They get up to 1,800 frames per run, retaining the last image between requests. With no callback the driver samples every tenth tick for compatibility. Sequential controls still run at 100 Hz. The benchmark adds practice resets, a static outline, code sealing, a 180-second simulated cutoff and partial credit. Automatic and manual checkpoint recovery are upstream behavior. No official retries are available.

## Lifecycle

The registry points to `instance_schema.py` and `contract.py`. Shared Game Exam code handles configuration, standard protocol validation, connection readiness, image pinning, instruction routing, isolated staging, collection, Harbor records, grading and the family reducer. `driftline-program/1.1` extends the standard task with a practice session, atomic versioned submissions, a QuickJS child process, a post-session race and an independent trajectory checker. The trusted job hook publishes Harbor's agent start and end events to sim and exports presentation files. These boundaries cannot be expressed by the ordinary immediate-step client alone.

Use Python 3.12 and Harbor 0.31.0 with Docker's containerd image store. The repository launcher installs the clock for suite selections and prepared jobs. Keep the prepared tasks for lock verification.

```sh
export GAME_NETWORK=restricted RCB_LIMITS_ENFORCE=1
# Use assigned NVIDIA device indices. On one GPU, keep the two tasks sequential.
export DRIFTLINE_CROSSOVER_GPU=0 DRIFTLINE_SHOWCASE_GPU=0
efe run --game-suite driftline --standard --for-agent-type coding --list
efe run --game-suite driftline --standard --game-agent-type coding --n-concurrent 1 -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name driftline-oracle
efe run --game-suite driftline --standard --game-agent-type coding --n-concurrent 1 -c configs/harbor/nop.json --plugin game_harbor:GameRecords --job-name driftline-nop
```

Use `efe run` for a prepared configuration as well. It installs the restricted network plugin and deduplicates the clock hook. The sim rejects missing Harbor clock evidence. Only one attempt with no retries is supported. Use a unique job name. The service closes at agent end, explicit finalization or 1,800 seconds (30 minutes) from the host start event. Each upload has one monotonic version and a SHA-256 of a canonical JSON envelope binding all accepted files to the instance. File whitespace in JSON is insignificant. The last accepted version survives a rejected upload. No candidate means no launch and zero score.

Only the signal from the collection hook initiates the official run. A one-shot marker prevents replay. The simulation is fresh and holds all private state. The driver runs in an additional resource-limited process with a bare QuickJS context, no host bindings or model calls. Driver failure ends the race. The public API has no official start, retry or rewind endpoint. An infrastructure fault invalidates the trial. The verifier is separate and network-disabled. It checks immutable live evidence including submission and trajectory digests, ticks, gate sequence, accumulated progress and final metrics. It never executes the driver's code. The trust boundary assumes a trusted simulator.

The simulator checks its 120-second wall-clock watchdog before each driver tick or batch of up to 250 recorded actions, including neutral padding. Timing starts before driver setup. Time inside trusted screen creation and rendering is excluded. The development clock includes all practice wall time. Collection allows 3,900 seconds for rendering and export, with a 3,960-second hook timeout. A batch may start at exactly 120 seconds. A finish in a batch that started on time counts even if the batch ends later. If another batch is needed after 120 seconds, the run is an environment error with no score. This safeguard is separate from the 18,000-tick game limit.

QuickJS must signal readiness before the simulator sends any submission bytes. Startup failures invalidate the run. An exception loading or running the submitted script is a policy error and retains earned progress. The verifier independently projects each trusted position onto the applicable gate-bounded road segment and rejects changes to the progress trace. It checks the null initial action and all subsequent controls against the native input rules. It compares recorded sequences tick by tick, including neutral padding. For dynamic drivers it checks a separate digest of the emitted controls bound to the sealed submission. This checks consistency with trusted simulator evidence without executing user code again.

## Ranking

The leaderboard covers both Crossover and Showcase in one job. The primary score for each track is `progress = best_mm / length_mm` (1 on finish). The overall completion is the **equal-weight mean** of the two ratios, so 100% and 30% yield 65%. The common family macro reports this mean. Harbor success still means a completed lap. Native return is zero.

Rank by exact overall completion descending, then total simulated race time ascending. The comparator uses rational distances before display rounding. Equal pairs share a rank (1, 1, 3). Sum `rank_time_ms` for the two courses. A finish costs 10 ms per driving tick after GO. The three-second countdown, development, rendering and computation are excluded. Tick 18,000 is inclusive. A timeout or driver error retains the furthest valid progress and costs 180,000 ms. No accepted submission counts as zero progress and 180,000 ms. A missing or invalid trial prevents ranking the job.

A complete pair produces a convenience `driftline-score.json` at job end. For the audited ranking, run from the same checkout as the jobs and retain the task copies recorded in their locks. Supply exactly one GameRecords job per agent/model. The JSON output contains per-track results, the exact fraction, total milliseconds and ranks. The optional CSV contains ranked agents. Oracle and nop appear separately in JSON under `controls`.

```sh
python scripts/driftline_leaderboard.py jobs/model-a jobs/model-b --csv ranking.csv > ranking.json
```

The command checks task digests against this suite, report code, provenance, trial locks, driver seals, traces and verifier results. It rebuilds the derived GameRecords report from the native Harbor lock and evidence before ranking. The source Exam digest and the staged Harbor task digest are checked separately. The native job files are unchanged. A filtered one-course job is useful for development only. Do not combine task versions, agent budgets or independent best laps across jobs. See [the task index](../../tasks/driftline/README.md).

Each ordered gate anchors its nominal distance. The route includes the 10 m from spawn to the arch after wrapping the course. The projection uses 3D segments sampled at most 1.5 nominal metres apart, local width and vertical residuals, wall surfaces, wheel contact and a bounded neighbourhood of the last accepted anchor. It conservatively rejects ambiguities, reverse motion and airborne updates. A landing can extend the search by the flight duration. Recovery cuts continuity, keeps the high-water mark and subtracts displacement to an inverted gate's exit until the next validated gate. Sub-gate credit stays below the following gate. This DNF rule is a benchmark extension. A legal native gate remains authoritative even when a shortcut evades intermediate samples.

The common GameDocker setup waits for a real main-container resource sample before agent execution. The clock hook cannot extend the upload window. Both tracks require an observed scope, a sealed summary, active enforcement, no resource violation, offline environment setup, an isolated verifier and a complete image record. Main has 2 CPUs, 4 GiB RAM, 256 threads and processes, and 2 GiB writable disk. Sim has 2 CPUs, 2 GiB RAM and 256 threads and processes, including Chromium, Playwright, Node and QuickJS. The simulator uses the GPU for rendering. The trusted monitor selects the same device for NVML readings. The agent and independent verifier do not receive a GPU. Use a Docker host with the NVIDIA Container Toolkit and Vulkan graphics. Select the device for each course with `DRIFTLINE_CROSSOVER_GPU` and `DRIFTLINE_SHOWCASE_GPU` (both default to device 0). Assign distinct available cards for concurrent trials. The simulator rejects a software renderer. The 1 GiB simulator VRAM declaration is monitored separately from the agent limits. Docker does not impose a hard VRAM cap. Inspect the simulator samples on an allocated card and avoid sharing it with other workloads.

The v2 observation profile keeps the full viewport, DOM and native HUD. CSS animations and transitions follow physics time. A persistent browser session produces lossless PNGs and shares a single frame per tick between client requests and RGB driver reads. The private `practice.jsonl` records request types, timestamps, session IDs, counters and endpoint metrics for evaluation audits. It is never exposed by the practice client. Keep results separate from SwiftShader v1 and legacy measurements.

## Replays

Every launched sim writes `artifacts/data/index.html` (offline interactive 3D with chase, far, cockpit, orbit, map, scrub, speed, focus and splits), a 30 fps map/driver MP4 (its small schematic preview is only used by the spectator export), poster, compressed tick evidence, frozen input and status. Use the HTML or MP4 for presentation. Keep the raw evidence and submitted strategies private. Rendering is derived from states, never another scored pass. The browser needs WebGL2 for Three.js. A lightweight perspective preview remains available if initialization fails.

For automatic multi-model export and optional 3D MP4, install host render dependencies before the job.

```sh
python -m pip install Pillow==11.3.0 imageio-ffmpeg==0.6.0 playwright==1.66.0
python -m playwright install chromium --only-shell
python scripts/driftline_gallery.py jobs
```

The job-end hook selects the earliest verified launched trial per model (including a graded submission sealed at agent timeout) for matching source Exam digests and instance hashes in sibling jobs. It excludes oracle and nop, and refuses mixed road digests. Comparisons are immutable under `jobs/driftline-comparisons/<key>/`. Up to eight cars share the GO timeline, with no collisions or rescaling. The player uses the focused camera without changing scores. Host-side 3D video goes under each job's `driftline-3d/` and alongside comparisons when the dependencies are present. Set `DRIFTLINE_VIDEO_3D=0` to skip this additional slow CPU export. It has no influence on the agent budget. A render error file can be investigated and the same evidence exported again.

```sh
B=game_first_exam/benchmarks/driftline
python "$B/replay.py" path/to/trial1/artifacts/data path/to/trial2/artifacts/data --names First Second --out comparison
python "$B/viewer/convert.py" comparison/index.html comparison/3D.mp4 --mode Far --focus 1
```

## Provenance and renderer build

`native/` contains unmodified TypeScript source dependencies and the two original JSON tracks from commit `efeedc54cfc58c968c4d9ada6fef8aacdbcb690f`. Node 22.23.4 uses the TypeScript loader hook to resolve extensionless imports. Bootstrap uses the same 100 Hz fixed steps as the native lap tests. Recheck the steering fixtures when changing runtime or engine. Cross-platform floating point may differ slightly.

The simulator loads `screen.zip` entirely offline via intercepted browser requests. Its contents are produced from the upstream HTML, source, asset tree and npm lockfile using the trusted `viewer/native.ts` entry. Rebuild in a clean temporary directory using Node 22.23.4, npm and Python 3.12. The archive includes the asset inventory, CC0 notices and Three.js MIT license. The sibling LICENSE covers upstream source. The agent and verifier images receive no browser payload.

```sh
B=game_first_exam/benchmarks/driftline
python "$B/viewer/build_screen.py" /path/to/pinned-driftline
sha256sum "$B/screen.zip"
```

The committed `scene.js` is the offline viewer payload. Its source is in `viewer/scene.ts` and `viewer/pack.py`. Rebuild with a clean upstream checkout and the following pinned tools.

```sh
npm install --prefix /tmp/driftline-build --no-save three@0.186.1 esbuild@0.25.12
export NODE_PATH=/tmp/driftline-build/node_modules
export PATH="$NODE_PATH/.bin:$PATH"
python "$B/viewer/pack.py" /path/to/pinned-driftline "$B/scene.js"
```

The packer inlines Kenney Race GLB, colormap and track pieces, resolves Vite asset glob imports, changes the Three.js backend to WebGL2 and omits WebGPU asphalt nodes. The viewer uses upstream track construction, road markings, rails, car rig, livery, wheel animation and chase logic, with its own lights, sky, low-poly trees and HUD. This spectator view is derived from the official trace. It is separate from the native observation renderer. Upstream code and tracks use BSD-2-Clause (see LICENSE). Kenney Car Kit and Racing Kit assets are CC0. Three.js uses MIT. The bundled script includes upstream notices and the asset inventory.

## Regression

Run `python ci_checks/check-games.py`, the common tests, `bash game_first_exam/tests/run.sh driftline` in the matching test environment and `python game_first_exam/tests/test_game_harbor.py`. Verify oracle and nop on both tracks. Include a DNF which recovers before failure, check decoded frames and open offline replays. Exporting derived media never grants a new official attempt.

[Reproducible engine comparison and minimum coding controls](../../tests/benchmarks/driftline/VALIDATION.md)
