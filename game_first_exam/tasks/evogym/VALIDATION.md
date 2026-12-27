# Integration check

## Offline coding interface

Walker, seed 0. A fixed control sequence completed 307 submissions in 7.32 service seconds. The live return was 0.15045791 and the primary score was 100. The MP4 decoded to 308 frames. The monitor started 2.95 seconds after the simulator container. The simulator ran with an init process, Xvfb and a working server. Only the health check hit `GET /status` before first use.

The pinned [EvoGym engine](https://github.com/EvolutionGym/evogym/tree/f63c649c688adda1accad5f86731aad96606388a) is installed as `evogym==2.0.0`. The adapter fixes the body, seed and objective. Each submitted vector advances the unmodified environment once. Early objective termination is an exam rule. The audit video uses EvoViewer at 600 × 300. The agent sees numeric state only.

[Native comparison](../../tests/native_evogym.py) ran in the sim image with network disabled. A second gym instance received the same seed and actions. Initial arrays, step observations, robot and package positions, reward, termination and truncation matched through each run. The calibration runs passed at 307, 198, 719 and 143 steps in exam order. With all targets set to 1.0 all four tasks timed out.

## Catcher regression in suite 0.4.0

The drop still uses seed 1 and the original 400-step time limit. The old platform passed at step 165 without moving. The new tray must travel right before impact. The package and obstacles, native reward and native step frequency are unchanged.

| Control | Steps | Native return | Independent score | Decoded frames |
|---|---:|---:|---:|---:|
| Move right, then stabilize | 198 | 0.649089 | 100 | 199 |
| Constant 1.1 | 400 | −4.431730 | 0 | 401 |

Both trials used the isolated coding interface and collection procedure below. The successful approach crossed the height gate at step 125 with robot x = 2.813 m. The final uninterrupted hold ran from step 149 through 198. The final package COM was (2.940, 0.549) m. Both live grades were valid and both videos had one initial frame plus one per action.

In the native comparison the four constant controls 0.6, 1.0, 1.1 and 1.6 all missed. Separate simulator checks also failed for motion in the wrong direction and insufficient travel. [Scoring tests](../../tests/test_evogym_scoring.py) use synthetic geometry for late arrival, loss of support, dropping to the floor and recovering, native failure and altered samples.

## Scope

- Merged `NJUAgent/main` at `a95d802`. The registry uses the shared client contract. Each task selects `coding`. Agent rationale and aggregation are in the [benchmark README](README.md).
- `python ci_checks/check-games.py` passed for 48 tasks. The common suite and all 57 tests in `test_game_harbor.py` passed under the respective test environment and Harbor 0.31.0.
- The minimal run used a restricted staging copy, a Docker internal bridge with no default route, the task health check and the Python client in main. Compose supplied the main image, log volume and process. Monitor and main depended on simulator readiness. The monitor sealed before simulator collection. A separate verifier ran with `--network none`. The step-event count matched the final record, the initial frame plus one frame per submission decoded successfully, and `recording.json` reported no error. Resource enforcement was on. The verifier reported a valid live grade, monitor present and no violations.
- The native Harbor restricted launcher was blocked before trial execution on Docker Desktop with WSL2 kernel `6.6.87.2`. Harbor's kernel probe requires `CONFIG_NFT_FIB_INET`, absent here. No unrestricted fallback was used. The Compose run cannot establish that Harbor job results and artifacts agree. Model and privilege-trajectory review were outside this round.
