# Crab Island

[Original game](https://play.js13kgames.com/crab-island/). The simulator checks the release hash. For local tests install Node and the Python requirements and run `python runtime_files.py "$CRABISLAND_PATH"` with CRABISLAND_PATH set to an empty directory.

Nine fixed random streams drive the original island generator, player and world updates. Each action holds movement and interaction keys for sixteen frames. The bridge omits drawing, tile sprite refresh, decorative smoke and menu dialogs. Position and nearby objects are observable. The spectator centers the player and shows objects schematically without the terrain layer. Resource and health thresholds replace open-ended survival. Reference policies visit nearby trees and allocate wood to blocks.

## Standard evaluation

Each of the [9 exams](../../tasks/crabisland/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/9 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/crabisland/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 9 wins, a losing control and recordings without a model call.
