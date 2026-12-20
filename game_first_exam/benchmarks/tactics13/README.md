# 13s Tactics

[Original game](https://play.js13kgames.com/13s-tactics/). The image verifies the published page at build time. For local tests install Node and the Python requirements and run `python runtime_files.py "$TACTICS13_PATH"` with TACTICS13_PATH set to an empty directory.

Every original map appears once. Boards 1 through 8 require clearing all rivals. Boards 9 through 13 use partial capture objectives. The bridge invokes native board construction, move highlighting, captures and opponent pathfinding. It replaces the canvas and audio with no-op handlers and the real clock with half a second per player move and seventeen scheduled opponent updates per 13-second response. Invalid destinations cost one decision without advancing game time. Videos show schematic piece types and teams. Reference routes were found by beam search and sampled play.

## Standard evaluation

Version 2.0.0 sets the agent deadlines to 185 / 176 / 167 / 158 / 65 / 62 / 131 / 122 / 113 / 104 / 95 / 86 / 77 seconds in exam order. The simulator retains the same challenges, initial states, action caps and win conditions. Wall-clock deadlines include planning, model latency and tool calls. Allow for machine and network differences when comparing results.

Each of the [13 exams](../../tasks/tactics13/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/13 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/tactics13/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 13 wins, a losing control and recordings without a model call.
