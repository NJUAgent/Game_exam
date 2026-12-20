# Soul Surf

[Original js13kGames release](https://play.js13kgames.com/soul-surf/) · [Competition entry](https://js13kgames.com/games/soul-surf)

This repository contains no game code or assets from the upstream release. The simulator downloads the published page during the build, verifies SHA-256 `742111a1f3f347387fde501835bd8646782d732d0b3b0fb319ad77c607e584c2` and runs the game offline. The original work remains subject to its author's terms. This adapter does not grant permission to redistribute the game or a built image containing it. For local tests install Node and the Python requirements in this directory, set `SOULSURF_PATH` to an empty directory and run `python runtime_files.py "$SOULSURF_PATH"`.

Find a host, collect all the tokens and activate the exit. Seven native courses are selected for their distinct traversal mechanics. The game runs at its published 120 Hz rate using the original stage loader, entity updates, sprite collisions, possession and interaction callbacks in Node. WebGL and sound are suppressed. The bridge intercepts the native next-stage call as success, skipping the next board. A clock advances switch timers only with simulated frames. Inputs imitate press, hold and release. Setup skips the menu. Death releases the spirit and does not reset the board. The exam disables manual resets. Native trajectories were checked with the public client. The two clocks are separate. Game movement and devices advance only when input is received, while the agent budget includes planning time.

The controller reads structured game state. Replays draw that state without using the original artwork.

## Standard evaluation

Each of the [7 exams](../../tasks/soulsurf/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/7 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/soulsurf/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 7 wins, a losing control and recordings without a model call.
