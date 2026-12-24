# Driftline · visual time trial

Run one coding session and one independent, deterministic race per course. This is a Game Exam protocol built on [Driftline](https://github.com/bborbe/driftline/tree/efeedc54cfc58c968c4d9ada6fef8aacdbcb690f), not an upstream agent leaderboard.

## Frozen settings

| Track | Gates | Reference finish after GO | Nominal route |
|---|---:|---:|---:|
| Crossover | 4 | 53,290 ms | 837,886 mm |
| Showcase | 7 | 82,250 ms | 1,522,566 mm |

The two action fixtures under the task solutions were recorded with the upstream test autopilot. They are for oracle validation only. Both preserve the native engine, resolved map, handling, effects, directional gate tests, manual and automatic recovery and finish timer. No AI opponent or randomized car is added. The client never receives the tracks, native source, oracle files, race evidence, pose, velocity, progress or gates as data. The root of the agent image contains only the public client and readiness helper from our files layers. The task image allows the repository's standard model API and package hosts.

The benchmark uses a CPU-rendered chase view (240 × 136 RGB, held for ten physics ticks) and static PNG outline. Unlike the browser game the sensing view omits decoration, numeric instruments and most visual effects. Its palette, occlusion and perspective are approximations. A final finish frame can be refreshed between image updates. Do not compare this profile with geometry-aware driving, or generalize same-map optimization to hidden tracks. The separate offline WebGL replay is spectator-only.

## Lifecycle

The suite launcher installs the DriftlineClock plugin. Use Harbor 0.23.0 with Docker, the pinned files layers and the repository installation instructions.

```sh
harbor run --game-suite driftline --standard --list
harbor run --game-suite driftline --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name driftline-oracle
harbor run --game-suite driftline --standard -c configs/harbor/nop.json --plugin game_harbor:GameRecords --job-name driftline-nop
```

If you bypass the suite launcher and use a prepared configuration directly, include `--plugin driftline_clock:DriftlineClock`. The sim rejects missing Harbor clock evidence. Only one attempt with no retries is supported. Use a unique job name. The service closes at agent end, explicit finalization or 1,800 seconds (30 minutes) from the host start event. Each upload has one monotonic version and a SHA-256 of a canonical JSON envelope binding all accepted files to the instance. File whitespace in JSON is insignificant. The last accepted version survives a rejected upload. No candidate means no launch and zero score.

Only the signal from the collection hook initiates the official run. A one-shot marker prevents replay. The simulation is fresh and holds all private state. The driver runs in an additional resource-limited process with a bare QuickJS context, no host bindings or model calls. Driver failure ends the race. The public API has no official start, retry or rewind endpoint. An infrastructure fault invalidates the trial. The verifier is separate and network-disabled. It checks immutable live evidence including submission and trajectory digests, ticks, gate sequence, accumulated progress and final metrics. It never executes the driver's code. The trust boundary assumes a trusted simulator.

The simulator checks its 120-second wall-clock watchdog before each driver tick or batch of up to 250 recorded actions, including neutral padding. Timing starts before driver setup. A batch may start at exactly 120 seconds. A finish in a batch that started on time counts even if the batch ends later. If another batch is needed after 120 seconds, the run is an environment error with no score. This safeguard is separate from the 18,000-tick game limit.

QuickJS must signal readiness before the simulator sends any submission bytes. Startup failures invalidate the run. An exception loading or running the submitted script is a policy error and retains earned progress. The verifier checks the null initial action and all subsequent controls against the native input rules. It compares recorded sequences tick by tick, including neutral padding. For dynamic drivers it checks a separate digest of the emitted controls bound to the sealed submission. This checks consistency with trusted simulator evidence without executing user code again.

## Ranking

The leaderboard covers both Crossover and Showcase in one job. The primary score for each track is `progress = best_mm / length_mm` (1 on finish). The overall completion is the **equal-weight mean** of the two ratios, so 100% and 30% yield 65%. The common family macro reports this mean. Harbor success still means a completed lap. Native return is zero.

Rank by exact overall completion descending, then total simulated race time ascending. The comparator uses rational distances before display rounding. Equal pairs share a rank (1, 1, 3). Sum `rank_time_ms` for the two courses. A finish costs 10 ms per driving tick after GO. The three-second countdown, development, rendering and computation are excluded. Tick 18,000 is inclusive. A timeout or driver error retains the furthest valid progress and costs 180,000 ms. No accepted submission counts as zero progress and 180,000 ms. A missing or invalid trial prevents ranking the job.

A complete pair produces a convenience `driftline-score.json` at job end. For the audited ranking, run from the same checkout as the jobs and retain the task copies recorded in their locks. Supply exactly one GameRecords job per agent/model. The JSON output contains per-track results, the exact fraction, total milliseconds and ranks. The optional CSV contains ranked agents. Oracle and nop appear separately in JSON under `controls`.

```sh
python scripts/driftline_leaderboard.py jobs/model-a jobs/model-b --csv ranking.csv > ranking.json
```

The command checks task digests against this suite, report code, provenance, trial locks, driver seals, traces and verifier results. It derives the ranking from evidence without rewriting Harbor reports. A filtered one-course job is useful for development only. Do not combine task versions, agent budgets or independent best laps across jobs. See [the task index](../../tasks/driftline/README.md).

Each ordered gate anchors its nominal distance. The route includes the 10 m from spawn to the arch after wrapping the course. The projection uses 3D segments sampled at most 1.5 nominal metres apart, local width and vertical residuals, wall surfaces, wheel contact and a bounded neighbourhood of the last accepted anchor. It conservatively rejects ambiguities, reverse motion and airborne updates. A landing can extend the search by the flight duration. Recovery cuts continuity, keeps the high-water mark and subtracts displacement to an inverted gate's exit until the next validated gate. Sub-gate credit stays below the following gate. This DNF rule is a benchmark extension. A legal native gate remains authoritative even when a shortcut evades intermediate samples.

After recording the agent end timestamp, the Driftline hook waits up to 11 seconds for a real monitor sample covering the trial before Harbor requests sealing. This accommodates short control jobs when the monitor started before the agent container. The hook cannot extend the upload window or supply a missing sample. Both tracks need sealed monitor summaries with observed scope, at least one sample and passing verifier resource checks. An incomplete job is rejected with the affected trial name.

## Replays

Every launched sim writes `artifacts/data/index.html` (offline interactive 3D with chase, far, cockpit, orbit, map, scrub, speed, focus and splits), a 30 fps map/driver MP4, poster, compressed tick evidence, frozen input and status. Use the HTML or MP4 for presentation. Keep the raw evidence and submitted strategies private. Rendering is derived from states, never another scored pass. The browser needs WebGL2 for Three.js. A lightweight perspective preview remains available if initialization fails.

For automatic multi-model export and optional 3D MP4, install host render dependencies before the job.

```sh
python -m pip install Pillow==11.3.0 imageio-ffmpeg==0.6.0 playwright==1.66.0
python -m playwright install chromium --only-shell
python scripts/driftline_gallery.py jobs
```

The job-end hook selects the earliest verified launched trial per model (including a graded submission sealed at agent timeout) for matching task checksums and instance hashes in sibling jobs. It excludes oracle and nop, and refuses mixed road digests. Comparisons are immutable under `jobs/driftline-comparisons/<key>/`. Up to eight cars share the GO timeline, with no collisions or rescaling. The player uses the focused camera without changing scores. Host-side 3D video goes under each job's `driftline-3d/` and alongside comparisons when the dependencies are present. Set `DRIFTLINE_VIDEO_3D=0` to skip this additional slow CPU export. It has no influence on the agent budget. A render error file can be investigated and the same evidence exported again.

```sh
B=game_first_exam/benchmarks/driftline
python "$B/replay.py" path/to/trial1/artifacts/data path/to/trial2/artifacts/data --names First Second --out comparison
python "$B/viewer/convert.py" comparison/index.html comparison/3D.mp4 --mode Far --focus 1
```

## Provenance and renderer build

`native/` contains unmodified TypeScript source dependencies and the two original JSON tracks from commit `efeedc54cfc58c968c4d9ada6fef8aacdbcb690f`. Node 22.23.4 uses the TypeScript loader hook to resolve extensionless imports. Bootstrap uses the same 100 Hz fixed steps as the native lap tests. Recheck the steering fixtures when changing runtime or engine. Cross-platform floating point may differ slightly.

The committed `scene.js` is the offline viewer payload. Its source is in `viewer/scene.ts` and `viewer/pack.py`. Rebuild with a clean upstream checkout and the following pinned tools.

```sh
npm install --prefix /tmp/driftline-build --no-save three@0.186.1 esbuild@0.25.12
export NODE_PATH=/tmp/driftline-build/node_modules
export PATH="$NODE_PATH/.bin:$PATH"
python "$B/viewer/pack.py" /path/to/pinned-driftline "$B/scene.js"
```

The packer inlines Kenney Race GLB, colormap and track pieces, resolves Vite asset glob imports, changes the Three.js backend to WebGL2 and omits WebGPU asphalt nodes. The viewer uses upstream track construction, road markings, rails, car rig, livery, wheel animation and chase logic, with its own lights, sky, low-poly trees and HUD. It is a derived presentation, not a screen recording of the hosted game. Upstream code and tracks use BSD-2-Clause (see LICENSE). Kenney Car Kit and Racing Kit assets are CC0. Three.js uses MIT. The bundled script includes upstream notices and the asset inventory.

## Regression

Run `python ci_checks/check-games.py`, the common tests, `bash game_first_exam/tests/run.sh driftline` in the matching test environment and `python game_first_exam/tests/test_game_harbor.py`. Verify oracle and nop on both tracks. Include a DNF which recovers before failure, check decoded frames and open offline replays. Exporting derived media never grants a new official attempt.
