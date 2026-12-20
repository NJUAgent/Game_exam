# 404 - (remain) not found

[Original js13kGames release](https://play.js13kgames.com/404-remain-not-found/) · [Competition entry](https://js13kgames.com/games/404-remain-not-found)

This repository contains no game code or assets from the upstream release. The simulator downloads the published page during the build, verifies SHA-256 `264ad0a29cea171abb947c9947f26a6d0184581b3889c4f18e11159183639379` and runs the game offline. The original work remains subject to its author's terms. This adapter does not grant permission to redistribute the game or a built image containing it. For local tests install Node and the Python requirements in this directory, set `REMAIN404_PATH` to an empty directory and run `python runtime_files.py "$REMAIN404_PATH"`.

Steer both players through native patrols to the same extraction zone. This suite covers original levels 1, 2, 3, 4, 5, 6, 8, 9, 10, 11. The bridge calls the Haxe level loader, player click handler, distraction handler and native actor update (including AI, pathfinding, line of sight and sound). Rendering is skipped and audio playback muted. Each click advances at fixed 30 Hz until a player's next turn, detection, or the game's next-level or ending callback. Clapping advances 31 ticks. Destinations are limited to the displayed movement cost range including the current tile. The locked version disables retries and rejects additional input after being spotted. Reference routes were found by searching native transitions. Levels without verified routes are excluded.

The controller reads structured game state. Replays draw that state without using the original artwork.

## Standard evaluation

Each of the [10 exams](../../tasks/remain404/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/10 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/remain404/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 10 wins, a losing control and recordings without a model call.
