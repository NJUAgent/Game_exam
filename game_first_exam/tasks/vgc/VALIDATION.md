# Integration check

## Suite 0.3.0 verification

The restricted Compose trial used the Python client against `vs-random`, seed 0. It attempted a duplicate switch 11 times. Each attempt returned `invalid_action`, preserved the observation and step, and allowed a legal follow-up. The final record contained 34 accepted submissions, 17 joint decisions and a native loss. The grade was valid with primary win fraction 0 and return 0. The MP4 decoded to 35 frames. The Showdown replay winner agreed with the recorded loss. No joint-order warning appeared.

Showdown listened on loopback. The main container could not reach port 7200. Under load the TCP listener sometimes preceded WebSocket readiness, so all opponent connections now allow 60 seconds for opening the local socket. The monitor started 16.09 seconds after the simulator container in the repeat trial. The PID budget is 256 to accommodate both the server and encoder.

Two additional [native duplicate-switch checks](../../tests/native_vgc.py) exercised 18 and 9 joint decisions, rejecting 12 and 7 duplicates. The [native mirror](../../tests/native_vgc_mirror.cjs) also ran during the 48 battles below. All 50 matches agreed from initialization through terminal events, including the actual Showdown seed and orders. Independent runs can differ because the Python seed alone does not seed the Showdown PRNG.

The 0.3.0 run excluded the two remote opponents. This historical sample cannot establish a complete 18-family ranking.

## Native series checks

The fixed-input smoke test chose the first listed move or the first legal action when a move was unavailable. It ran the adapter in a network-disabled policy container with the same pinned assets, checked the configuration fingerprint, then called the metric validator at series end. These 48 battles check execution and scoring. They are not independent Harbor trials or model scores.

| Family | Submissions | Battles | Wins | Primary |
|---|---:|---:|---:|---:|
| `vs-bc-heldout` | 16 | 1 | 0 | 0.0 |
| `vs-bc` | 18 | 1 | 0 | 0.0 |
| `vs-bcsp-heldout` | 82 | 5 | 0 | 0.0 |
| `vs-bcsp` | 98 | 5 | 0 | 0.0 |
| `vs-bcsp16-heldout` | 94 | 5 | 0 | 0.0 |
| `vs-bcsp16` | 82 | 5 | 0 | 0.0 |
| `vs-maxbasepower-heldout` | 18 | 1 | 0 | 0.0 |
| `vs-max-base-power` | 14 | 1 | 0 | 0.0 |
| `vs-random-heldout` | 12 | 1 | 0 | 0.0 |
| `vs-random` | 36 | 1 | 0 | 0.0 |
| `vs-simpleheuristics-heldout` | 20 | 1 | 1 | 1.0 |
| `vs-simple-heuristics` | 10 | 1 | 0 | 0.0 |
| `vs-sp-heldout` | 100 | 5 | 2 | 0.4 |
| `vs-sp` | 90 | 5 | 0 | 0.0 |
| `vs-sp16-heldout` | 82 | 5 | 0 | 0.0 |
| `vs-sp16` | 62 | 5 | 0 | 0.0 |

## Evidence checks

On the isolated coding run, the accepted sequence matched the step events. Adding the reward increments in order reproduced the final return and the independent grade. Rejected commands were logged separately and produced no video frame. The monitor found no violations. No paid model or interactive agent was run.

The shared report aggregator was checked with the calibration rows. Removing a task or marking a trial as an environment fault suppressed the full macro. An empty report had no observed score. Duplicate attempts were rejected and different observation profiles formed separate groups. The 16 runnable families had an observed macro of 0.0875 in this batch. The full 18-family macro was absent. The two LLM instances were checked for explicit offline refusal. The held-out sampler matched the native team builder for seeds 0, 1 and 17.

## Scope

- Merged `NJUAgent/main` at `a95d802`. The registry uses the shared client contract. Each task selects `coding`. Agent rationale and aggregation are in the [benchmark README](README.md).
- `python ci_checks/check-games.py` passed for 62 tasks. All 123 common and scoring tests and all 57 tests in `test_game_harbor.py` passed under the respective test environment and Harbor 0.31.0.
- The minimal run used a restricted staging copy, a Docker internal bridge with no default route, the task health check and the Python client in main. Compose supplied the main image, log volume and process. Monitor and main depended on simulator readiness. The monitor sealed before simulator collection. A separate verifier ran with `--network none`. The step-event count matched the final record, the initial frame plus one frame per submission decoded successfully, and `recording.json` reported no error. Resource enforcement was on. The verifier reported a valid live grade, monitor present and no violations.
- Harbor 0.31.0 was retried with restricted networking and an offline calibration controller. The native Harbor restricted launcher was blocked before trial execution on Docker Desktop with WSL2 kernel `6.6.87.2`. Harbor's kernel probe requires `CONFIG_NFT_FIB_INET`, absent here. No unrestricted fallback was used. The Compose run cannot establish that Harbor job results and artifacts agree. Model and privilege-trajectory review were outside this round.

## Remote opponent validation

The reference programs played against real DeepSeek Flash opponents. These single trials check the protocol and grading. They cannot estimate win rates. Calls include all inference during warm-up.

| Task | Seed | API replies | Public steps | MP4 frames | Native return | Win |
|---|---:|---:|---:|---:|---:|---:|
| vgc-vs-llm-i01-standard | 0 | 9 | 12 | 13 | 0 | 0 |
| vgc-vs-llm-heldout-i01-standard | 0 | 10 | 12 | 13 | 0 | 0 |

The run used Harbor 0.31.0 task staging in restricted mode, then Docker Compose with enforcement enabled. The reference program ran in main. All three application containers lacked a default route and failed the external TCP probe. Main could not resolve the opponent. Neither API credentials nor a Docker socket were provided to the containers. Only the host decision process contacted the provider. The monitor sealed before simulator collection.

Each run ended by native termination. The count of accepted actions and the sum of their rewards agreed with the final record. The decoded video contained the initial frame plus one per action. A separate verifier ran with `--network none`, read-only evidence, one CPU and 1 GiB RAM. Each grade had `result_valid=true`, `graded_by_live=1`, zero infrastructure errors, a present monitor and no resource violations. A fresh offline verifier reproduced the reward record. Flipping only the win flag on an evidence copy invalidated that grade.

The native Harbor launch stopped before execution with `network_mode='allowlist' is not supported`. Docker Desktop on WSL2 kernel 6.6.87.2 lacks Harbor's required NFT_FIB_INET support. There is no successful Harbor job result for these trials. No public mode fallback was used. Recheck the launcher on a supported Docker kernel before certifying Harbor job artifacts.

Self-checks on the branch covered 62 frozen tasks with `python ci_checks/check-games.py`, 123 common and scoring tests, 57 Harbor integration tests and 5 opponent tests. To reproduce the checks from the repository root with the project installed, run the following commands. The final launch commands require the dedicated host credential and incur API charges.

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/test_game_opponent.py
export RCB_LIMITS_ENFORCE=1
harbor run --game-suite vgc --standard --family vs-llm -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
harbor run --game-suite vgc --standard --family vs-llm-heldout -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

Both Showdown replays recorded a Player 2 win. No invalid joint action warning appeared.
