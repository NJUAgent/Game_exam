# Crab Island · Resource challenge

This variant tests collecting and building on a fixed island. The original game has no resource finish line. The Exam stops at the first decision boundary that meets all targets, or on death. Each control interval spans up to 16 native updates, limiting fine steering. You see numeric positions and nearby objects instead of the rendered terrain. The native tile refresh runs on every update.

[Original game](https://play.js13kgames.com/crab-island/). The simulator checks the release hash. For local tests install Node and the Python requirements and run `python runtime_files.py "$CRABISLAND_PATH"` with CRABISLAND_PATH set to an empty directory.

Nine fixed random streams drive the original island generator, player and world updates. Each action holds movement and/or interaction keys (or releases all keys for wait) for sixteen frames. The bridge runs the complete pinned page, dismissing all three introductory dialogs with Enter before the first update. Its original scene updates the player, tiles, trees, crabs and smoke. The plane and smoke consume randomness shared with live crabs, so omitting these decorative objects changes the course. The first observation preserves the native pre-update tree list. The scene refreshes the list around the spawn on the next frame. Position and nearby objects are observable. The spectator centers the player and shows objects schematically without the terrain layer. Resource and health thresholds replace open-ended survival. Reference policies visit nearby trees and allocate wood to blocks.

In the test image, `python game_first_exam/tests/test_crabisland.py` compares all nine reference runs, the loss control and a movement-only trace against the full upstream script. It drives the keyboard and animation callbacks, one frame at a time, with canvas drawing disabled. Every 16 frames it checks the position, tile, trees, crab positions, supplies, blocks and health against the adapter. The upstream game has keyboard controls only. The `coding` entry uses the shared numeric client and has no mouse or video input.

## Standard evaluation

Each of the [9 exams](../../tasks/crabisland/README.md) starts independently. The seeds in exam order are 42, 44, 45, 46, 43, 50, 48, 53 and 54. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/9 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/crabisland/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 9 wins, a losing control and recordings without a model call.
