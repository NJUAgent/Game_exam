# Cardice

[Original 2020 game](https://play.js13kgames.com/cardice/) · [LinkeDOM](https://github.com/WebReflection/linkedom)

Each run begins with a fresh generated dungeon, color class combination and deck. The fourteen exams use independent fixed random streams. Each requires completing one more floor than the preceding exam. The last floor is the original boss battle. On returning to the map after the requested floor, the player must have the specified health, gold and deck size. For floor 14 the check happens on the end screen after collecting or skipping the final reward.

The bridge runs the published inline script inside LinkeDOM. It drives the original map buttons, die-to-card drop handlers, enemy turns, reward screens and shop. The DOM shim closes three incomplete selector parentheses for parser compatibility. It skips cosmetic canvas drawing, runs scheduled callbacks in simulated time order, chooses the initial class and automatically advances healing and the reward splash. Class switching, deck removal and menus are outside the action set. Recordings use a schematic spectator. Random choices, including dice and enemy moves, share one seeded stream per exam.

The build fetches the two dependencies and verifies SHA-256 digests. The upstream HTML, library and assets are external. For local tests, use Node.js and the benchmark Python requirements. Set `DICEVAULT_PATH` to an empty cache directory and run `python runtime_files.py "$DICEVAULT_PATH"` from here.

## Standard evaluation

Each of the [14 exams](../../tasks/dicevault/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/14 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/dicevault/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 14 wins, a losing control and recordings without a model call.
