# Rainwormhole

[Rainwormhole, js13kGames 2026](https://play.js13kgames.com/rainwormhole/). For local tests, install Node.js and the Python requirements, set `CLOUDWORM_PATH` to an empty directory and run `python runtime_files.py "$CLOUDWORM_PATH"`. The Docker build downloads the same release. Startup verifies the page against the pinned SHA-256 digest. The repository ships the adapter and reference actions, without the game page or its art.

All 21 native rooms appear once. Room numbers preserve the original numbering. Exam order begins with basic portal placement and proceeds to timing, moving objects, beam routing and compound maneuvers. Single attempts can have uneven difficulty.

The bridge runs the original avatar, cursor, ray, movement, portal, collision and exit logic. Each decision applies keyboard input or a pointer offset for a fixed number of native ticks. The mouse follows its designated body pivot while aiming, preserving joint limits and convergence time. Portals retain their native momentum transfer. Browser rendering and audio are disabled. The adapter stops on the original exit trigger or on the first attempt to restart after death. Crate resets remain active. A schematic spectator displays the grid, portals, beams and moving bodies.

## Standard evaluation

Each of the [21 exams](../../tasks/cloudworm/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/21 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/cloudworm/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 21 wins, a losing control and recordings without a model call.
