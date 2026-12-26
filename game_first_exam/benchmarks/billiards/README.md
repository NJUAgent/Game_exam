# Billiards Exam

The ranked suite is `billiards-v0.3.0`. It runs all 66 frozen questions in standard mode: 20 three-cushion, 17 Libre, 17 Sagu, and 12 snooker. Each question is a fixed table and one accepted stroke. The agent can observe repeatedly and submit through the public client. There is no reset or practice stroke.

## Ranking and reported metrics

**The leaderboard sorts complete runs by `macro_primary_score` in descending order.** A ranked entry needs one valid result for every question in the 66-question suite. The four papers each contribute one quarter. Questions have equal weight within their own paper. Equal macro scores share a rank.

| Reported metric | Definition |
| --- | --- |
| Single-question score (`exam_fraction`) | Native points divided by the frozen question's maximum, capped at 1. The result also stores raw points, the maximum and the individual components. |
| Question mean (`mean_primary_score`) | The arithmetic mean of the 66 normalized question scores. |
| Four-paper mean (`macro_primary_score`) | The arithmetic mean of the four paper means. This is the ranking score. |
| Full-points rate (`success_rate`) | The fraction of valid questions with raw points at or above their question maximum. |

There are no difficulty weights. Agent timeouts are graded on the accepted episode. An episode with no accepted shot earns zero. Simulator, infrastructure, model-service and evidence failures are invalid runs and require a replacement attempt for the affected question. A filtered job can be complete for its own selection. Its reported macro is diagnostic only. Use `ranking.py` on a retained full job to check eligibility against the current source digests and rebuild the report through the shared GameRecords reader. It rejects subsets, stale sources, unverified evidence, unmonitored runs, changed time budgets, extra instructions and Oracle/nop controls. Never combine trial rows from different jobs to obtain a higher score.

For one question, compare the unrounded `exam_fraction` in descending order. Equal fractions share a rank, even when raw points overflow the maximum. For the suite, let `T`, `L`, `S` and `N` denote the unrounded question means for the 20, 17, 17 and 12 questions respectively. Rank by `(T + L + S + N) / 4`. Use percentages only for display. A missed shot or a valid zero-shot timeout remains in its paper's denominator.

## Native scoring

| Paper | Questions | Native points and question maximum |
| --- | ---: | --- |
| Three-cushion | 20 | The closest qualifying cue-ball approach to the second object ball earns up to 3 points after the native three-cushion condition. At most 2 ball radii earns 3 points, over 2 and at most 3 earns 2, and over 3 and below 4 earns 1. The scorer accepts 4 radii inclusively, but the engine only records near misses strictly inside that distance. No qualifying approach earns 0. Questions 19 and 20 each add one positional point for a maximum of 4. The other questions have a maximum of 3. |
| Libre | 17 | Contact with both object balls earns 3 points. Each of the three eligible balls positioned in the goal earns 1 more point. Each question has a maximum of 6. |
| Sagu | 17 | Cue-ball contact with both IDs 2 and 3 earns 3 points. The cue ball and those two object balls can earn 1 positional point each. Each question has a maximum of 6. |
| Snooker | 12 | Each non-cue pot earns 3 points on a potting question. Safety questions 8 and 11 award positional points only. The maxima are 1 for question 8, 2 for question 11, 3 for questions 5 and 12, and 4 for the other eight questions. |

Three-cushion tracking selects the stationary object ball when only the cue ball and the other object ball are moving. All cue-ball cushion events count, including repeats before the first collision. Hitting the target before the three hits have registered closes the proximity opportunity. In snooker, potted colors are respotted before position scoring and retain their pot credit on potting questions.

Each position check uses the designated ball's final center and includes the ellipse boundary. Carom and position credit are computed independently. Numeric tolerances and ball events come from the pinned native engine. Raw points can exceed a question's nominal maximum when the native point components allow it. The leaderboard normalizes and caps each question before aggregation.

## Agent selection and timing

All 66 tasks explicitly route `coding` to `instruction.md` through `metadata.agent_instructions.by_type`. Each uses `game-standard/2.2`, `billiards-table-v1`, action-stepped time and the shared `client_exam` contract. The public Python client exposes geometry via `spec()`, structured balls, zones and flags via `observe()`, and accepts one fixed-width `shoot` command with five signed or unsigned integer fields via `step()`. Agents can compute offline from public observations. The direct text agent currently requires an enumerated action set and a grid profile. The direct vision agent requires enumerated actions and native RGB. Both CUA interfaces require a live canvas and wall-clock dynamics. Billiards provides no player image or desktop. Review video is collected after play.

The budget is 600 wall-clock seconds on 61 questions and 1200 on Libre 10 and 15 and Sagu 1, 11 and 14. The outer session includes planning, startup and tool use. The simulator starts its own countdown on the first observation or accepted stroke. Reading `spec()` leaves it idle. The client caps `time_left_s` at the monitor deadline. One accepted stroke runs until rest and terminates even on a miss. A rejected input spends no stroke. Retrying an identical request ID and payload returns the cached answer. The native 90-second simulated settling guard is an environment fault if exhausted.

## Running and auditing

Use [Harbor 0.31.0 and Game Exam's launcher](../../../docs/protocol/running.md) from the repository root. The task sources support the framework's public staging convention. Use `--game-network restricted` for evaluation. An unrestricted development run is ineligible. Compare only matching suite versions, budgets, observation profiles and model settings. Keep earlier calibration and v0.2.x prompt results separate.

```bash
export RCB_LIMITS_ENFORCE=1
harbor run --game-suite billiards --standard --for-agent-type coding --list
harbor run --game-suite billiards --standard --for-agent-type coding -i '*sagu-q01*' \
  -c configs/harbor/codex-deepseek.json --game-network restricted --show-instruction
harbor run --game-suite billiards --standard --for-agent-type coding -i '*sagu-q01*' \
  -c configs/harbor/oracle.json --game-agent-type coding --game-network restricted \
  --plugin game_harbor:GameRecords --job-name billiards-oracle
```

The preview makes no model call. Use `configs/harbor/nop.json` with a different job name for a zero-shot control. For the full model evaluation, first configure the selected [coding agent](../../../configs/harbor/README.md) and its inference endpoint.

```bash
harbor run --game-suite billiards --standard --for-agent-type coding \
  -c configs/harbor/codex-deepseek.json --game-network restricted \
  --plugin game_harbor:GameRecords --job-name billiards-evaluation
python game_first_exam/benchmarks/billiards/ranking.py jobs/billiards-evaluation
```

Retain the staged tasks and the Harbor job, including `config.json`, `lock.json`, `result.json`, `game-provenance.json`, `runtime-images.json`, trial artifacts, verifier outputs and `game-report/summary.json`. Keep them outside version control. The eligibility check refreshes the derived game report only.

## Isolation and native source

The main service waits for a nonempty simulator PID file before starting. The shared server writes that file after registering its collection signal handler. This allows an immediate exit with no stroke to seal a valid zero-point episode even when the opening replay takes time to render. The readiness check makes no game request.

The restricted runner prebuilds and pins images, removes raw network capability and isolates the simulator on a private bridge. Setup and the separate verifier run offline. Agent egress is limited to `sim` and at most the configured model host. Oracle and nop need only `sim`. The monitor records CPU, memory, processes and writable disk, then seals the record before collection. Main has 1 CPU, 1 GiB RAM, 256 processes and 2 GiB writable disk. The simulator has 1 CPU, 1 GiB RAM and 128 processes. The verifier binds the trusted terminal record to the instance and initial state, validates native events and ball inventory, and recomputes points without executing agent code. Physics runs only in the simulator.

[SOURCE.json](SOURCE.json) pins [tailuge/billiards](https://github.com/tailuge/billiards/tree/cd1a9ce98bef06f94bd6921e5aae059e50724ba3) and its archive hash. The build compiles the unmodified upstream TypeScript modules and the local Node bridge. `Table.advance` uses the browser's 1/512-second step, Mathavan cushions, native cue strike, pockets and proximity tracking. The four `dist/exam/*.html` diagrams supply rack coordinates in their original order. Target IDs are stored in sorted order because membership determines credit. Snooker racks settle before the stroke, and the first-shot foul rule respots colors before final scoring. The Python verifier follows `dist/exam/exam.js`, including the order of floating-point operations in the ellipse test.

The numeric command supplies the final cue parameters directly. It bypasses browser-side aim adjustments such as automatic cue clearance. The benchmark fixes seed 0 and replaces the browser's interactive aim, randomized starting direction, practice and best-of-retry UI with one numeric stroke. It omits example shots and aim hints. Coordinates use meters with positive y upward. Angle and elevation use microradians, speed uses millionths of m/s and offsets use millionths of a ball radius. The bridge projects combined offset lengths above 450001 units to 450000. The web UI rounds displayed percentages. Game Exam retains raw points and caps the unrounded fraction at one. The upstream example strokes on three-cushion 12 and 16 yield 0/3 and 1/3. Those Oracle entries are partial.

A single public step spans many native ticks. The simulator renders a separate 720×390 top-down audit replay at 6 fps from the opening table, every 85 ticks and the final positions. A no-shot episode retains six still frames. This is a schematic view of the same native trajectory, with no WebGL camera or player controls. Check `billiards-replay.json` for tick count, frame count and encoder status together with `recording.json`, `episode.jsonl`, `final.json`, `replay.mp4` and `replay.last.png`. Rendering never changes the grade.

Third-party layouts and the standalone engine and bridge retain GPL-3.0. The build checks the upstream archive hash and compiles the separately running engine. Distributors of the simulator image should provide the corresponding pinned upstream archive, `native/engine.ts`, package files and `native/source.sh` with the [license](native/LICENSE).
