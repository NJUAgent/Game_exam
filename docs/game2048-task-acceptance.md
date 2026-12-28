# Frozen Task acceptance record

Base: upstream `main` at `a95d802ad08697cb8d41b5cb886ce3cdf12651e2`. This revision updates existing PR #10; it does not create another PR.

## Checks run

| Check | Observed result |
|---|---|
| `python ci_checks/check-games.py` | 45/45 frozen tasks conform; suites, schemas, contracts, image pins, task digests and monitoring invariants pass |
| `bash game_first_exam/tests/run.sh common` | 116 tests pass |
| `python game_first_exam/tests/test_game_harbor.py` | 57 tests pass under Harbor 0.31.0 |
| `bash game_first_exam/tests/run.sh game2048` | 9 contract tests and 3 native tests pass, plus the frozen-reference checks |
| Native simulator Dockerfile | Builds with pinned dependencies |
| Actual Harbor Oracle runs | 1/1 valid, successful, complete records |

The common test image was supplemented with the already installed PyYAML 6.0.3 development dependency, read-only. The initial host environment lacked NumPy, and the unmodified common image lacked PyYAML; these were test-environment failures, corrected before the successful checks. Native tests used the actual pinned simulator images, not engine doubles.

## Actual Task outcomes

| Task | Accepted actions | Primary score | Native return | Decoded video frames |
|---|---:|---:|---:|---:|
| `game2048-2048-i01-standard` | 1222 | 24428 | 24428.0 | 1223 |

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
bash game_first_exam/tests/run.sh game2048
# Back in the host Harbor environment:
harbor run --game-suite game2048 --for-agent-type coding --list
harbor run --game-suite game2048 --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --jobs-dir jobs \
  --job-name game2048-revised-acceptance -y
```

## Minimal machine-readable run record

[Oracle acceptance JSON](validation/game2048-oracle.json) records the actual job/trial IDs, Task and instance digests, native outcomes, network policy, monitor seal and artifact hashes. The corresponding full local bundle retains the referenced recordings.
