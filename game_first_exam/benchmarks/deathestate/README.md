# Death Estate

[Original js13kGames release](https://play.js13kgames.com/death-estate/) · [Competition entry](https://js13kgames.com/games/death-estate)

This repository contains no game code or assets from the upstream release. The simulator downloads the published page during the build, verifies SHA-256 `9cbe9cc0cb90b353c5b04ae74f03392b0c366acd81fb69646633a68def9deea0` and runs the game offline. The original work remains subject to its author's terms. This adapter does not grant permission to redistribute the game or a built image containing it. For local tests install Node and the Python requirements in this directory, set `DEATHESTATE_PATH` to an empty directory and run `python runtime_files.py "$DEATHESTATE_PATH"`.

Design a 15 by 15 road network and allocate space for incoming polyomino houses. The bridge uses the original grid, road editing and connectivity checks, request generation, rotation, skip feasibility check, placement and occupied area counter. The request stream uses a seeded 32-bit LCG in place of Math.random (initial state 42 + 65537 times the challenge number). The rendering, sound, cursor and menus are skipped. Native roads are drawn by their endpoints. Observations use increasing row number downward, reflecting the original game vertically, and use a top-left placement anchor. Each challenge finishes once the native occupied cell counter meets its target, or when the game has no road-accessible space or usable request and skip left. The nine exam targets increase from 12 to 150 occupied cells. A search comparing legal placements against adjacent occupied cells and access to remaining road frontages produced the reference routes.

The controller reads structured game state. Replays draw that state without using the original artwork.

## Standard evaluation

Each of the [9 exams](../../tasks/deathestate/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/9 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/deathestate/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 9 wins, a losing control and recordings without a model call.
