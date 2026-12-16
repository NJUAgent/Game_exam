# PUZZLATORY

[Original js13kGames release](https://play.js13kgames.com/puzzlatory/) · [Competition entry](https://js13kgames.com/games/puzzlatory)

No upstream game code or assets are vendored. The simulator downloads the published page during the build, verifies SHA-256 `38c4eb7da96ab0592f1ef1053c4ec421cebbc681140da7311862e96d6c823d5e` and runs the game offline. The original work remains subject to its author's terms. This adapter does not grant permission to redistribute the game or a built image containing it. For local tests install Node and the Python requirements in this directory, set `PUZZLATORYEXAM_PATH` to an empty directory and run `python runtime_files.py "$PUZZLATORYEXAM_PATH"`.

Carry cubes through gravity and time inversions in the original platforming game. Eight exams cover seven rooms. Room IDs are zero-based native indices. Ascent and Delivery require the native level transition. Five other exams measure specific in-game milestones instead of requiring a full clear. The last exam chains three earlier goals into one attempt. The stack checks stationary overlapping horizontal extents on adjacent rows and the active left slot. The timeline checks the held cube and hero time flags. Reversal requires an active inverted slot and an open portal. The inversion and crossing exams count distinct original time inverters touched and use native gravity counters or horizontal position. See the exact goal table in the task index.

The bridge calls play and draw from the published script, retaining the original hitboxes, physics, cube history, gravity, paradox checks, win transitions and return-stage countdown. A headless surface drops graphics calls. Sound, dialogs, menus and transition animation are skipped. The introductory room's delayed unlock callback is scheduled on the 30 ms game clock. Death, paradox or countdown exhaustion closes the exam instead of restarting the room. Each action holds a control for a specified number of native callbacks. Each room starts in a fresh process, reached objectives switch automatically, and the last requested objective takes precedence on the final tick. References were played against native transitions.

The standard client receives structured state. The replay is a separate schematic rendering of those observations and does not embed any art from the game.

## Standard evaluation

Each of the [8 exams](../../tasks/puzzlatoryexam/README.md) starts independently with seed 42. One point requires the full objective by the final permitted action and within the time budget. Each exam contributes 1/8 of the suite score. The standard agent timer starts when the session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/puzzlatoryexam/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 8 wins, a losing control and recordings without a model call.
