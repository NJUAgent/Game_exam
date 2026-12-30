# Hallucinating Splines

The [v1.1.1 suite](../../../configs/game_suites/hsplines.toml) runs one offline city per standard episode. The two frozen tasks are independent planning problems. The same final city supplies both leaderboards for its task.

| Family | Seed | Months | Command cap | Agent wall clock | Reference population | Reference score | Reference funds |
|---|---:|---:|---:|---:|---:|---:|---:|
| starter | 42 | 12 | 256 | 1200 s | 200 | 785 | 16558 |
| waterfront | 123 | 120 | 1024 | 1200 s | 800 | 773 | 16694 |

The reference policy is a deterministic integration test. The budgets are provisional until model calibration. A batch of up to 50 placements counts as one command, as does a line or rectangle. A failed placement costs a command. A syntax rejection costs no command. Each city starts with 20000 funds. No paid model or external game account is required for these tests.

## Harbor 0.31.0 interface

Both tasks declare `coding` in `metadata.agent_instructions.by_type`. A program decodes the 120×100 public tile array, reads structured stats and sends coordinate-bearing text through `GameClient.step`. Only `advance` moves simulated time. The current direct agents require enumerated actions and a player crop or RGB image. The CUA interfaces require a live RGB canvas. The replays are produced after play and are never an observation.

The [registry](../../../configs/game_benchmarks.toml) loads the frozen instance schema and a [host-side contract](../../benchmarks/hsplines/contract.py). It delegates instance, interface, image and collection checks to the standard client contract. It additionally checks the bounded slow-replay command that follows the simulator seal and the demo artifact directory. The [acceptance notes](../../../docs/hsplines_acceptance.md) record the checks and run conditions.

## Agent reference

Each instruction gives the task limits, scoring, a read-only example and a lookup command. Both agent images copy the same [city manual](../../benchmarks/hsplines/city_manual.md) to `/app/city_manual.md`. It documents the offline command set, public observations and game mechanics. Reading it requires no network or game action and uses wall time. The manual is optional and is not injected into the prompt.

Edit the shared source once. A manual change requires a new `hsplines-files` version and digest, updated Dockerfile references and regenerated task digests. Compare results only within matching frozen tasks.

## Native behavior and adaptation

The simulator builds [DunnWithAI/hallucinating-splines at bd2ba29](https://github.com/DunnWithAI/hallucinating-splines/tree/bd2ba292f3b73721b0b09b0aab7e2671742bd90c) from a SHA-256 checked archive on Linux x86-64. It retains the upstream source, LICENSE and ATTRIBUTION.md in /opt/hsplines/source. The engine derives from Micropolis and micropolisJS under GPLv3 with EA additional terms. The worker and other TypeScript code use the upstream MIT terms. This integration adds an offline bridge and is independent of the hosted service. Node 22.16.0 and esbuild 0.25.12 archives are pinned in [build_engine.py](../../benchmarks/hsplines/build_engine.py).

- Each simulator starts one Node process with the native CityDO and HeadlessGame. It disables Cloudflare persistence and per-minute web rate limits. Account, publishing, cross-city, funding and disaster administration APIs are unavailable. No reset is exposed.
- The native map generator runs with its own seeded stream. The episode also seeds the process-wide random stream with upstream mulberry32 for repeatable dynamics after initialization.
- Only advance changes the calendar. HeadlessGame.tick takes months, internally running 64 phase ticks per month. One year means tick(12), increasing cityTime by 48. The wrapper clips the final advance to the deadline. The native insolvency counter adds the whole requested interval when it ends at zero funds, and otherwise resets. It ends play at 12 or more, with bankruptcy taking priority at the horizon.
- The public profile provides tile IDs, full public statistics, demand, census history and action feedback. city_tools.py reads this snapshot to sample buildable anchors or extract regions. It supplies no engine flags or hidden layers. The service caches observations after commands because native statistics reads can update populationDelta. The audit video is a schematic tile rendering. It is outside the agent observation.
- Construction, optional automatic infrastructure, lines, rectangle outlines, batch stopping, fees and fiscal effects use the upstream worker. The text grammar uses integer coordinates and percentages. Out-of-map rectangles fail before drawing. Batches retain committed changes up to and including any costs of a failing action.
- The isolated verifier checks trusted final evidence against the frozen instance and census counters. Population deltas sum to the final population. The city score is read directly from the engine, avoiding a stale hosted leaderboard cache. No balance bonus or score adjustment is applied. A completely undeveloped city that reaches the horizon is valid with population 0 and score 500. Early exits and bankruptcy keep their actual metrics.

## Run and compare

Run from the repository root after installing the Game Exam checkout. Use a Docker containerd image store so locally built files-only images resolve by digest. Initial builds need access to GitHub codeload, npm and Python package archives.

~~~bash
python scripts/prepare_games.py --suite hsplines --validate-only
harbor run --game-suite hsplines --standard --for-agent-type coding --list
harbor run --game-suite hsplines --standard --game-agent-type coding --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name hs-oracle
harbor run --game-suite hsplines --standard --game-agent-type coding --game-network restricted -c configs/harbor/nop.json --plugin game_harbor:GameRecords --job-name hs-nop
python scripts/hsplines_rankings.py jobs/hs-oracle jobs/hs-nop > /tmp/hsplines-rankings.json
~~~

Use one attempt per task and retain prepared tasks, locks and artifacts. The [ranking command](../../../scripts/hsplines_rankings.py) reads those files without modifying them. It checks the Harbor locks, prompt delivery, network records and run settings. It compares the packaged task across entrants excluding only the staged Agent identity. It regrades the sealed city and checks the verifier metrics and both copies of the numeric reward.

Each task has two descending tables, `by_population` and `by_score`. Both require a city that reached the horizon without bankruptcy and a complete trial audit. Filtering happens before ties are ranked (1, 1, 3). A missing monitor excludes that trial even when resource enforcement was off. Check job-wide image coverage separately before publication.

Keep `verifier/hsplines.sha256` with each v1.1.1 trial. The separate verifier records SHA-256 checksums for the final city, monitor summary, samples and events. The ranking command compares those files with the verifier's copy. It checks the monitoring window against the Harbor trial and Agent execution, requires ordered timestamps and a main-container sample, then recomputes resource peaks and violations. A copied sample file, missing checksum or inconsistent record excludes the affected trial from both boards.

Retained v1.1.0 trials have no verifier checksums. The script recognizes the frozen verifier by its file digest and applies the timing and resource checks. These historical records cannot establish byte-for-byte identity. Run the two suite versions separately and preserve the original Harbor and verifier records on trusted storage.

`expected` counts all planned trials and `completed` counts the cities eligible for both boards. The following groups have no rank.

- `audit_incomplete` retains scores, the in-game completion flag and `evidence_gaps` for diagnosis.
- `unfinished` contains audited early exits and bankruptcies.
- `invalid` contains missing trials, conflicting scores and other invalid records.

Tasks never share a ranking. A mixed job can contain other benchmarks, which are ignored.

Harbor success records horizon_completed only. The framework uses population as its compatibility primary metric. Use the two per-task rankings for comparisons. The generic family macro has no role in either ranking. For a negative control, run python scripts/run_games.py --suite hsplines --mode standard --agent tamper in a separate job. The tamper fixture changes the solution digest and must be audited separately.

## Regression checks

~~~bash
python ci_checks/check-games.py
docker build -f game_first_exam/tests/envs/hsplines.Dockerfile -t game-tests:hsplines .
docker run --rm --network none -v "$PWD:/repo:ro" game-tests:hsplines bash game_first_exam/tests/run.sh hsplines
python game_first_exam/tests/test_game_harbor.py
~~~

The native tests compare reference checkpoints with independent HeadlessGame runs, including hashes of the public grid, statistics, termination, replay frame counts and extra reads. They cover empty cities, bankruptcy, early exit, budget limits, worker failure, evidence checks, idempotency, partial batches, auto-infrastructure and separate rankings.
