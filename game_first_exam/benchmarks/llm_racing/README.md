# LLM Racing

One Harbor coding session produces a single ES module. The practice server and detached verifier send this source over stdin to a new QuickJS worker per circuit. The public driver development kit defines the 50 Hz control interface. Upstream CarSim integrates at 500 Hz and owns the flying start, track limits, sector order, interpolation, strikes and termination. Node never imports the submitted module. The host preflight validates the common instance envelope; the submitted-program interface is versioned as `llm-racing-program/1.0`.

| Suite | Practice circuits | Official circuits | Eligible for website |
| --- | --- | --- | --- |
| llm-racing-smoke | Silverstone | Silverstone, proto-ring | No |
| llm-racing | Monaco, Silverstone, Portimão | Monaco, Silverstone, Portimão, Barcelona, Spa, proto-ring | Yes |

As of suite version 1.0.2, the verifier and leaderboard reject inconsistent lap records. A valid finish requires a positive finite `lap.time` and an equal `lapTime`. A deleted finish retains its raw time with `lap.valid` false and `lapTime` null. Retirements, timeouts and NO ENTRY have both `lap` and `lapTime` null. Scoring and ranking for consistent results are unchanged.

Suite version 1.0.1 introduced the Game Exam driver guide in `kit/DRIVER_SPEC.md` and retained the public starter from 1.0.0. The guide replaces upstream CLI instructions, strategy hints and TypeScript support claims with the actual JavaScript submission and practice API. Smoke exercises the valid-lap count only. The championship exporter breaks ties by mean valid time. Keep results from different task digests separate.

Development lasts 1,800 wall seconds including coding, thinking and practice. There is no count limit on laps or short checks. Practice seed is 1. The official seed is 2026 and each track has one flying lap, up to 300 simulated seconds. Undisclosed geometry is unavailable for practice but all drivers receive the current circuit at init. The default egress allows the OpenAI API endpoint. Models requiring another endpoint need an explicitly recorded provider configuration. Official runs should use an agent configuration with web tools disabled.

The suite launcher attaches the Docker-specific `racing_clock:RacingClock` plugin. It copies native Harbor timestamps and the phase exit into the isolated trial service. For direct Harbor invocation on a preassembled task, pass this plugin explicitly. The sim seals its practice journal after agent collection. The detached verifier reads the frozen final file and the trusted snapshot. A missing, empty, oversized, invalid UTF-8 or byte-identical starter is NO ENTRY. On interruption a modified untested file falls back to the latest clean practice if available. A clean practice finishes with zero off-tracks and zero strikes. The common resource monitor checks the trial separately.

```bash
harbor run --game-suite llm-racing-smoke --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
harbor run --game-suite llm-racing --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
python scripts/racing_leaderboard.py jobs/<championship-job> > leaderboard.json
```

Each trial's `verifier/event.json` records native classifications, sectors, full precision lap times, source and track identity, practice count and development duration. The same directory holds the selected driver, per-circuit gzipped replays and a top-down MP4 for entries that start. The leaderboard ranks entries by valid circuits completed in descending order, then by mean valid lap time in ascending order. The mean uses the full-precision lap times of the circuits completed with a valid lap. Deleted laps, retirements and timeouts contribute no time. Exact ties share a rank. Competitors with zero valid laps share the lowest rank and have no mean. The exporter lists no-entry and invalid trials separately. GameRecords uses the valid-circuit count, and event records retain the six-circuit total for fully completed events. Never pool smoke and championship seconds. Oracle trials are validation fixtures and should be published separately from real model results.

Upstream source, dependency and asset pins are in SOURCE.json and package-lock.json. The native simulation, sandbox and development kit are MIT licensed. Track-specific licenses and OpenStreetMap / TUMFTM attribution are in kit/TRACK_SOURCES.md. Asset files contain their native attribution. The championship total, disconnected verifier, source-size boundary, time-only practice and top-down MP4 are Game Exam adaptations.
