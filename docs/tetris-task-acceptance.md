# Frozen Task acceptance record

Base: upstream `main` at `a95d802ad08697cb8d41b5cb886ce3cdf12651e2`. This revision updates existing PR #6; it does not create another PR.

## Checks run

| Check | Observed result |
|---|---|
| `python ci_checks/check-games.py` | 47/47 frozen tasks conform; suites, schemas, contracts, image pins, task digests and monitoring invariants pass |
| `bash game_first_exam/tests/run.sh common` | 116 tests pass |
| `python game_first_exam/tests/test_game_harbor.py` | 57 tests pass under Harbor 0.31.0 |
| `bash game_first_exam/tests/run.sh tetris` | 10 contract tests and 3 native tests pass, plus the frozen-reference checks |
| Native simulator Dockerfile | Builds with pinned dependencies |
| Actual Harbor Oracle runs | 3/3 valid, successful, complete records |

The common test image was supplemented with the already installed PyYAML 6.0.3 development dependency, read-only. The initial host environment lacked NumPy, and the unmodified common image lacked PyYAML; these were test-environment failures, corrected before the successful checks. Native tests used the actual pinned simulator images, not engine doubles.

## Actual Task outcomes

| Task | Accepted actions | Primary score | Native return | Decoded video frames |
|---|---:|---:|---:|---:|
| `tetris-lines-1-i01-standard` | 31 | 2 | 28.0 | 32 |
| `tetris-lines-10-i01-standard` | 159 | 13 | 290.0 | 160 |
| `tetris-lines-4-i01-standard` | 67 | 5 | 67.0 | 68 |

These are reference program results, not model success rates. Reaching the task target does not terminate the native engine. The reference program exits after its stored actions, and the shared collector grades the state reached.

For every frozen seed, a separately instantiated native engine was compared at reset and after every reference action: internal audit state, native RGB, reward and termination flags agree. Each trace was then continued to natural game-over. Continuation scores are separate diagnostic results and are not the Task reference scores above. A deliberately failing policy on each seed was accepted as a valid failure; forging its success flag was rejected by metric validation.

## Evidence and boundaries

The Harbor job has complete image and instruction provenance. Each source Task digest matches the report's exam digest, and the instance hash, initial-state hash, action order, reward sum, final event, verifier score and decoded video frame count agree. Each sealed monitor has samples and no reported violation. Agent execution used the common restricted allowlist route (only the internal simulator for Oracle); the separate verifier had no network. There are no custom model gateways or privileged game endpoints.

Docker CPU, memory and PID limits follow the common configuration. The monitor's additional enforcement/penalty switch remains upstream default `RCB_LIMITS_ENFORCE=0`; these acceptance runs do not establish behavior under that optional enforcement switch or deliberate resource exhaustion. The 600-second clock and public action cap remain part of each Task. Missing/invalid coverage is retained by the common reducer; scores use the declared native metric without normalization. The suite is marked development and does not establish calibrated difficulty or model discrimination.

Full Harbor records, trajectories, videos and sealed monitors are retained outside the public source tree in the accompanying local acceptance bundle. No real-model evaluation was run, as requested. These local results do not assert hosted GitHub CI status or publication of images to a registry.

## Reproduction

Install the repository's Harbor 0.31.0 environment, prepare the files-only images as documented, then run:

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
# Run the following inside the matching pinned native test image:
bash game_first_exam/tests/run.sh tetris
# Back in the host Harbor environment:
harbor run --game-suite tetris --for-agent-type coding --list
harbor run --game-suite tetris --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --jobs-dir jobs \
  --job-name tetris-revised-acceptance -y
```

## Minimal machine-readable run record

[Oracle acceptance JSON](validation/tetris-oracle.json) records the actual job/trial IDs, Task and instance digests, native outcomes, network policy, monitor seal and artifact hashes. The corresponding full local bundle retains the referenced recordings.

## Accounting correction (supersedes the original five-field metrics)

The original validator did not link total lines to the reward ledger. Changing only the recorded line totals from 2/5/13 to 3/6/14 was incorrectly accepted. The corrected adapter records `line_clear_counts[k]`, the number of rewarded placements clearing k lines (k=0..4), and `terminal_lines_cleared` separately. The verifier requires:

- placements = sum(counts);
- lines = sum(k * counts[k]) + terminal_lines_cleared;
- line-clear reward = board_width * sum(k^2 * counts[k]);
- native return = placements + line-clear reward.

A native terminal placement may clear rows while its reward is overwritten by game-over zero. Its line count is constrained to 0..4 and requires native termination. Old records without the ledger are rejected and must be rerun. The Tetris files image is version 0.1.1, with updated source pin, Task digests and initial-state hashes; the native engine, actions and scoring formula are unchanged.

Regression commands include `python game_first_exam/tests/test_tetris_record_tampering.py jobs/tetris-accounting-fix` in the pinned test environment. It accepts the three actual records and rejects copies with only the line total incremented by one through the shared grader. See the updated minimal JSON for the replacement Harbor runs.
