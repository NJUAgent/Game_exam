# Integration check

## Offline coding interface

Random Fight, seed 0. Repeating `forward_attack` produced a native loss in 29 steps and 0.54 service seconds. P1 earned −1 and P2 earned +1. The primary score was 0, with a valid result. The MP4 decoded to 30 frames. The monitor started 3.05 seconds after the simulator container.

The [engine source](https://github.com/como-research/FootsiesGym/tree/f0c36a81686b409a427e05ced0098ed5c65b78ad) identifies the core. Its Python package version is 1.1.0. The installed `footsies-gym==1.2.0` wheel adds the single-game C fight-state API. The eight C source assets and the rule bot matched the source archive. The image compiles the library during build and probes `imageio==2.37.0` and `imageio-ffmpeg==0.6.0`. The 800 × 480 video is a schematic rendering. It is unavailable to the player. The adapter applies six native actions with frame skip 4 and delay 8. Frozen opponents and series scoring are exam rules.

[Native comparison](../../tests/native_footsies.py) duplicated each joint input into a second C environment. Reset observations, per-step features, info, both rewards and both ending flags matched on all four tasks. Constant `forward_attack` took 29, 4000, 8016 and 145 steps across the 1, 1, 3 and 5 duel schedules. Zero wins in these negative tests does not establish solvability. The independent verifier recomputes native zero-sum totals and exam success from completed duels.

## Scope

- Merged `NJUAgent/main` at `a95d802`. The registry uses the shared client contract. Each task selects `coding`. Agent rationale and aggregation are in the [benchmark README](README.md).
- `python ci_checks/check-games.py` passed for 48 tasks. The common suite and all 57 tests in `test_game_harbor.py` passed under the respective test environment and Harbor 0.31.0.
- The minimal run used a restricted staging copy, a Docker internal bridge with no default route, the task health check and the Python client in main. Compose supplied the main image, log volume and process. Monitor and main depended on simulator readiness. The monitor sealed before simulator collection. A separate verifier ran with `--network none`. The step-event count matched the final record, the initial frame plus one frame per submission decoded successfully, and `recording.json` reported no error. Resource enforcement was on. The verifier reported a valid live grade, monitor present and no violations.
- The native Harbor restricted launcher was blocked before trial execution on Docker Desktop with WSL2 kernel `6.6.87.2`. Harbor's kernel probe requires `CONFIG_NFT_FIB_INET`, absent here. No unrestricted fallback was used. The Compose run cannot establish that Harbor job results and artifacts agree. Model and privilege-trajectory review were outside this round.
