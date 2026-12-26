# LLM Racing

One coding session produces a JavaScript driver for a single car. A driver is tested on public practice tracks, then the collected program gets one flying lap per official circuit. Development and practice share **1,800 wall seconds** with no attempt cap. Official driving uses simulated time, independent of the development clock.

| Suite v1.1.0 | Practice (seed 1) | Official (seed 2026) | Ranking |
| --- | --- | --- | --- |
| `llm-racing-smoke` | Silverstone | Silverstone, proto-ring | Development check only, 0–2 valid circuits |
| `llm-racing` | Monaco, Silverstone, Portimão | Monaco, Silverstone, Portimão, Barcelona, Spa, proto-ring | Championship, 0–6 valid circuits |

## Exam and agent

Both standard Tasks declare **coding**. The Agent reads the public kit, edits `/app/output/driver.js`, and uses `racing.py` to query status or run a fresh short check or practice lap. The submitted program receives track geometry and public car data at initialization, then numeric telemetry at 50 Hz. It returns throttle, brake and steering. The four direct-model and computer-use interfaces cannot submit this program through their per-step action or screen controls. There is no live image input. The review video is generated after the run.

The host registry binds `instance_schema.py` and `contract.py`. The contract reuses the public `game-submission/1.0` instance validator, service connection, collection hook check, instruction routing and common network, monitor and reporting pipeline. The verifier also validates the frozen submission instance. The default collected-files layout expects a local engine in the Agent image and two collection hooks. Racing keeps the engine in a separate practice service and requires its sealed journal. The custom layout checks every files-image binding to keep official-only assets out of both the kit and practice engine.

The trusted contract requests a Harbor job plugin, `racing_clock:RacingClock`, once per selected job. It sends lifecycle timestamps and the Agent exit reason to the trial's own Docker service. The service rejects runs that start or finish at or after its deadline. The final journal is collected as `artifacts/data/practice-final.json`, leaving `verifier/final.json` for official metrics. If invoking Harbor from a separately prepared config, pass the clock plugin explicitly. The suite commands below attach it automatically.

## Native engine and scoring

The [upstream release](https://github.com/David-Crty/llm-racing/tree/2dd11facbd194c16f2f9a7859be33b47f5c3678b) is pinned in `SOURCE.json`. The worker uses the upstream sandbox, `runSession`, `CarSim`, vehicle model, six track files and `cars/proto.json`. The offline build omits the track authoring importer and its export. Game Exam supplies the practice API, JavaScript-only entry point, two-stage track selection, verifier, championship aggregation and 480×320 review rendering. The renderer samples native replay positions every 30 frames plus each final frame at 12 fps. It does not affect physics or scoring.

A fresh QuickJS instance loads the same source from stdin for each circuit. The native engine handles the 3 s rolling launch, 500 Hz physics, two ordered checkpoints, interpolated finish, 300 s lap limit, track limits, strikes and retirements. A finish takes precedence over a new excursion on the same physics step. An earlier recorded excursion deletes the lap. There is no per-step reward or percentage normalization.

The racing grader handles conditions outside the generic submission grader. A missing, blank, invalid UTF-8, oversized (over 256 KiB) or byte-identical starter file is **NO ENTRY**. On interrupted development, a changed eligible file without a clean practice finish falls back to the latest clean practice source if present. Clean means a practice finish with zero off-tracks and zero strikes. A driver error can result in an ECU failure. Missing trusted evidence, a failed worker process or inconsistent lap timing invalidates the trial. A valid finish needs a positive finite native `lap.time` equal to `lapTime`. A deleted finish retains the raw time and has a null `lapTime`. Retirements, timeouts and non-entries have neither lap nor time.

GameRecords reports valid circuit count and groups the two families separately. Full success requires all official laps to be valid. Only the championship enters the leaderboard. Rank by valid circuits descending, then mean valid lap time ascending, using full precision. Exact ties share rank. Entered drivers with no valid laps share last place without a mean. Non-entries and invalid trials are listed separately. The championship total exists only for six valid laps. Supply one preregistered job per configuration. Compare only the same frozen Exam, delivered instructions and instance. Keep development controls separate from real model results.

## Reproduce on Harbor 0.31.0

Use the [repository setup](../../../README.md) and the default restricted network. Game Exam stages the source task before launch. It drops NET_RAW from main, isolates the practice service and disables network access during setup and independent grading. The Agent phase allows only `sim` plus at most one approved model API host. Oracle and nop require only `sim`. Public-network runs are ineligible for the championship.

```bash
python ci_checks/check-games.py
harbor run --game-suite llm-racing --standard -c configs/harbor/codex-deepseek.json --show-instruction
RCB_LIMITS_ENFORCE=1 harbor run --game-suite llm-racing-smoke --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name racing-smoke -y
RCB_LIMITS_ENFORCE=1 harbor run --game-suite llm-racing --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name racing-championship -y
python scripts/racing_leaderboard.py jobs/racing-championship
```

Use `configs/harbor/nop.json` with a fresh job name for the negative control. For native tests, build the engine in this directory with Node 22.23.4 using `npm ci && node native/build.cjs`, then run `python game_first_exam/tests/test_llm_racing.py` from the repository root.

Retain the Harbor job and its prepared tasks. Audit practice requests in `artifacts/data/practice.jsonl`, the original output in `artifacts/app/output/`, and official results in `verifier/event.json`, `final.json`, `metrics.json`, `reward.json` and `resource_limits.json`. Started events include the frozen driver, compressed native replays and a top-down MP4. Dependency and asset pins are in `SOURCE.json` and `package-lock.json`. The native simulation, sandbox and development kit are MIT licensed. Track-specific licenses and OpenStreetMap / TUMFTM attribution are in [TRACK_SOURCES.md](kit/TRACK_SOURCES.md).
