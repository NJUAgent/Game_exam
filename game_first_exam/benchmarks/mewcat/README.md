# Non-Mewtonian Cat

[Original js13kGames release](https://play.js13kgames.com/non-mewtonian-cat/) · [Competition entry](https://js13kgames.com/games/non-mewtonian-cat)

This repository contains no game code or assets from the upstream release. The simulator downloads the published page during the build, verifies SHA-256 `a3e1cb133cb154608311f1d90187dc499e626cd3e9ef8424e6654626d9cd3962` and runs the game offline. The original work remains subject to its author's terms. This adapter does not grant permission to redistribute the game or a built image containing it. For local tests install Node and the Python requirements in this directory, set `MEWCAT_PATH` to an empty directory and run `python runtime_files.py "$MEWCAT_PATH"`.

Play all nine original boards with gravity, growth, shrinking and hazards. The bridge uses the published level initializer and the gameplay update callback. It skips animation between decisions, replaces audio with a no-op and supplies one directional input until the body settles. The game's completion marker records wins. Entering the game's automatic recovery animation ends the exam as a loss. Undo, manual reset and retry are disabled. Suite 2.0 begins with two single boards, then requires 2, 3, 3, 4, 5, 7 and 9 boards in one attempt. Family names are stable identifiers, not board selectors. Each series shares a single decision limit with two to four moves beyond the reference length. The engine advances immediately to a fresh board after a clear. The last series includes all nine boards. A search over the native transitions produced the reference routes.

The controller reads structured game state. Replays draw that state without using the original artwork.

## Standard evaluation

Each of the [9 exams](../../tasks/mewcat/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/9 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/mewcat/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 9 wins, a losing control and recordings without a model call.
