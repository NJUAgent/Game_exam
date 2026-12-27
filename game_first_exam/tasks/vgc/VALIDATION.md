# Integration check

## Offline coding interface

vs-random, seed 0. The bundled heuristic finished a battle in 42 submissions (21 paired decisions) and 3.72 service seconds. Showdown recorded a loss. Return and win fraction were both zero. The MP4 decoded to 43 frames. The monitor started 13.95 seconds after the simulator container. Showdown listened on `127.0.0.1:7200`. A connection from main to `sim:7200` failed. No invalid joint order warnings appeared. The simulator PID limit was raised from 128 to 256 after the original limit blocked the live encoder.

[Native comparison](../../tests/native_vgc.py) checked the pinned fork on the same live Showdown battle. Two seed-0 runs covered 12 and 14 paired decisions, including 9 and 11 deliberately rejected duplicate switches. The pending choice, observation and native call count did not change on rejection. Native turn, active HP, converted orders, rewards and ending flags were checked against the live wrapper and the final win flag. Showdown randomness is independent of the Python seed, so this is not an independent deterministic replay.

Both LLM matchups are retained but require a remote opponent and cannot run in this offline architecture. Their absence prevents a complete 18-family ranking. Do not count them as losses.

## Native series checks

The fixed-input smoke test chose the first listed move or the first legal action when a move was unavailable. It ran the adapter in a network-disabled policy container with the same pinned assets, checked the configuration fingerprint, then called the metric validator at series end. These 48 battles check execution and scoring. They are not independent Harbor trials or model scores.

| Family | Submissions | Battles | Wins | Primary |
|---|---:|---:|---:|---:|
| `vs-bc-heldout` | 18 | 1 | 0 | 0.0 |
| `vs-bc` | 16 | 1 | 0 | 0.0 |
| `vs-bcsp-heldout` | 86 | 5 | 0 | 0.0 |
| `vs-bcsp` | 78 | 5 | 0 | 0.0 |
| `vs-bcsp16-heldout` | 76 | 5 | 0 | 0.0 |
| `vs-bcsp16` | 64 | 5 | 0 | 0.0 |
| `vs-maxbasepower-heldout` | 28 | 1 | 0 | 0.0 |
| `vs-max-base-power` | 20 | 1 | 0 | 0.0 |
| `vs-random-heldout` | 28 | 1 | 0 | 0.0 |
| `vs-random` | 20 | 1 | 0 | 0.0 |
| `vs-simpleheuristics-heldout` | 18 | 1 | 1 | 1.0 |
| `vs-simple-heuristics` | 10 | 1 | 0 | 0.0 |
| `vs-sp-heldout` | 88 | 5 | 0 | 0.0 |
| `vs-sp` | 68 | 5 | 0 | 0.0 |
| `vs-sp16-heldout` | 82 | 5 | 0 | 0.0 |
| `vs-sp16` | 76 | 5 | 0 | 0.0 |

A forced switch in `vs-sp16` initially exposed a move index for an empty slot. The frozen opponent now uses the same native order conversion check before policy inference. Three additional five-battle runs completed with 62, 84 and 86 submissions.

## Scope

- Merged `NJUAgent/main` at `a95d802`. The registry uses the shared client contract. Each task selects `coding`. Agent rationale and aggregation are in the [benchmark README](README.md).
- `python ci_checks/check-games.py` passed for 62 tasks. The common suite and all 57 tests in `test_game_harbor.py` passed under the respective test environment and Harbor 0.31.0.
- The minimal run used a restricted staging copy, a Docker internal bridge with no default route, the task health check and the Python client in main. Compose supplied the main image, log volume and process. Monitor and main depended on simulator readiness. The monitor sealed before simulator collection. A separate verifier ran with `--network none`. The step-event count matched the final record, the initial frame plus one frame per submission decoded successfully, and `recording.json` reported no error. Resource enforcement was on. The verifier reported a valid live grade, monitor present and no violations.
- The native Harbor restricted launcher was blocked before trial execution on Docker Desktop with WSL2 kernel `6.6.87.2`. Harbor's kernel probe requires `CONFIG_NFT_FIB_INET`, absent here. No unrestricted fallback was used. The Compose run cannot establish that Harbor job results and artifacts agree. Model and privilege-trajectory review were outside this round.
