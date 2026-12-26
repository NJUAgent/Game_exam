# SpaceChem Bench for Game Exam

One Standard episode per puzzle. The agent writes programs to construct and optimize SpaceChem Community Edition (CE) exports. It may run many designs on the same puzzle. Valid designs enter a Pareto frontier immediately. There is no hidden test set or final-selection action.

## Suites

- `spacechem-smoke` selects Slightly Different and Challenge: In-Place Swap. Each oracle exercises two incomparable scores.
- `spacechem` selects 55 puzzles, 37 research and 18 production. The time policy follows [Wincon's method](https://github.com/wincon-research/spacechem-bench/tree/d28a28864ce749d71f142a6f140049cb812b44e2) and the [website](https://spacechem.wincon.dev/). Easy gets 600 seconds, medium 2400, hard 3600. The explorer JSON separately lists 30 minutes for sensing_3, sensing_4, fusion_6 and 45 for research_6, quantum_3, organic_5. This suite follows the published method for all six.
- Use Harbor 0.31.0 with the editable project installed. Use Docker with the containerd image store for local files-only digests. The base, monitor, tool packages and egress sidecar must be available. The local image has not been published.

All 55 Exams declare `coding` with the default English instruction. Agents program a CE generator and use text uploads with structured feedback (`ce-text-v1`, action-stepped). Direct text and vision agents currently expect enumerated actions. There is no pixel observation or interactive desktop for CUA or its viewer. Recorded frames are for review only. Oracle and NOP are deterministic controls.

The registry uses the shared client contract and the SpaceChem instance schema. The only client extension chunks CE text to fit the request limit. The source package keeps the standard host allowlist. Restricted staging narrows this to `sim`, with a single approved model API host only when needed. Setup and the separate verifier are offline. Public runs are disabled for these Exams.

From the repository root, install the editable project and the benchmark requirements. Select a fresh job name for each run.

```bash
export RCB_LIMITS_ENFORCE=1
harbor run --game-suite spacechem --standard --for-agent-type coding --list
harbor run --game-suite spacechem-smoke --standard -c configs/harbor/codex-deepseek.json --show-instruction
harbor run --game-suite spacechem-smoke --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name sc-oracle -y
harbor run --game-suite spacechem-smoke --standard -c configs/harbor/nop.json --plugin game_harbor:GameRecords --job-name sc-nop -y
python game_first_exam/benchmarks/spacechem/report.py jobs/sc-oracle --smoke
```

For 55 tasks use `spacechem` and omit `--smoke`. Run the report from the repository checkout with the SpaceChem dependencies installed. Retain the complete Harbor job including both job and trial locks, result files, game provenance, the game report, verifier metrics and rewards, and sealed `artifacts/data/final.json` files. Keep the prepared task directories at the paths recorded in the lock. The report checks both the staged package and the source Exam, including instruction selection. A standalone summary is insufficient.

The single-job report rebuilds the public Harbor report in a temporary directory, requires complete audit evidence, matches each trial to its planned task and agent, replays all retained designs against the checkout's frozen instances, checks verifier and Harbor results, terminal events, cumulative rewards and live frame counts, and compares the derived per-trial and aggregate metrics with the saved summary. A conflict or missing evidence stops publication. This checks consistency within a trusted collection boundary. It cannot authenticate a replacement of the entire job. Compare only complete full-suite jobs with matching `task_set_sha256` and evaluation conditions. Rank eligible full-suite runs by descending unrounded mean Record Proximity. Equal means tie. Secondary metrics are descriptive. The two-task smoke suite is diagnostic. Oracle replays known designs and does not estimate model ability.

The agent build checks the pinned Codex archive on every cache lookup. An invalid entry is removed under a shared-cache lock. Only verified temporary downloads are renamed into place. Use the matching checkout for historical jobs. Harbor 0.23 evidence cannot establish 0.31 isolation.

## Protocol and trust boundary

`spacechem_client.py` wraps GameClient. `spec().puzzle` includes a sanitized level, buildings, geometry, blank template, reactor examples and actual output counts. An upload is a begin chunk, optional append chunks (1800 raw bytes each), then a SHA-256 run request. RPCs count as steps. The service accepts one UTF-8 export up to 64 KiB. New begin replaces a partial transfer. Invalid designs return diagnostics. Observe after a lost response. The agent image receives the public clients, connection code and the offline manual at /app/manual.md. The restricted trial cannot access the archive or GitHub.

`adapter.py` maintains one session. `simulation.py` strips claimed scores and binds the frozen level. SChem assertions are required. Run without Python optimization. Precognition checks happen before insertion. An inconclusive check fails. Each run has a 25 million cycle ceiling and a 20 s main-thread Linux timer to bound collection latency. SChem uses its native 2 million cycle precognition budget. Harbor owns the actual agent cutoff. The service clock begins with observe/action and the per-run guard begins with the first upload. An in-flight request may finish during collection.

The sealed metrics include the CE text of each distinct retained triple. The offline verifier reconstructs every retained design in a fresh SChem instance and recomputes its score, frontier and return. It trusts the isolated service to record all successes. No submitted Python runs in the verifier. Evidence mismatches invalidate trials. Live video shows search progress. For an independent molecular diagram with atom positions, bonds, waldo markers, output progress and pipe occupancy, choose a verified artifact and zero-based index.

```bash
python game_first_exam/benchmarks/spacechem/replay.py path/to/artifacts/data/final.json replay.mp4 --index 0
```

The renderer samples about 600 frames at most plus the final state, displays up to 12 pipes, and checks the score with acceleration disabled. Long designs may render slowly.

## Scoring

Minimize cycles, reactors, symbols. A point dominates another when no coordinate is worse and at least one is better. Ties keep the earliest design. Unsolved puzzles receive zero. Reward increments telescope to Record Proximity. Harbor success is binary. Each puzzle is its own family, so the complete macro score is the mean over all puzzles.

1. Record Proximity averages archive minimum divided by agent minimum independently per axis, times 100. Different designs may supply each minimum. A zero agent denominator gives 1. Scores are uncapped.
2. Sum Score compares the smallest combined C+R+S in each set, times 100.
3. Hypervolume divides the dominated volume by the reference frontier volume, times 100. The box uses twice each archive maximum and a unit width on degenerate axes.
4. Coverage takes the minimum over archive points of the best agent match, where match is the smallest archive-to-agent coordinate ratio, times 100.
5. New points count distinct retained triples neither tied nor dominated by the archive. Report the count and number of affected puzzles.

## Reproduction and licenses

[Wincon](https://github.com/wincon-research/spacechem-bench) snapshot 2026-11-04-v1, MIT in WINCON_LICENSE. Each task README credits the model. The sole puzzle without a model export, organic_5, uses the [community 839/2/93 export](https://github.com/zachtronics-leaderboards/spacechem-leaderboard/blob/3d749c1480fe5166ef3c544f7eba8f2d4b9aa5d7/MAIN/organic_5/839-2-93.txt), MIT in ARCHIVE_LICENSE. The [frozen explorer data](https://spacechem.wincon.dev/charts/frontier.json) supplies exact per-puzzle community triples. Relative to parsing every unflagged raw archive row it omits three comma-formatted scores on mining_5 and one on mining_6. The snapshot test pins the downloaded bytes and compares 880 episodes across 16 models at published precision.

[SChem 0.35.0](https://github.com/spacechem-community-developers/SChem/tree/019dbb829351fa52cbf6b5b15896ef1051a9f311) is included unmodified except omission of CLI and packaging files. Observe Clean Room MIT terms in schem/LICENSE, including the source-access restriction. No commercial client, art, video or sound is bundled. Wincon ran the original Linux game and additionally checked random inputs with SChem. Here both execution and replay use SChem. The CE interface, diagnostics, per-run limits and lack of original histogram, editing tools and reminders differ. Report Game Exam results separately from the original leaderboard.

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
docker build -f game_first_exam/tests/envs/spacechem.Dockerfile -t game-tests:spacechem .
docker run --network none --rm -v "$PWD:/repo:ro" game-tests:spacechem bash game_first_exam/tests/run.sh spacechem
docker build -t game-agent:spacechem game_first_exam/tasks/spacechem/spacechem-bonding-5-i01-standard/environment
python game_first_exam/tests/benchmarks/spacechem/check_agent_image.py game-agent:spacechem
python game_first_exam/tests/benchmarks/spacechem/check_snapshot.py path/to/frontier.json
python game_first_exam/tests/benchmarks/spacechem/check_engine.py path/to/SChem
```
