# Uniwax

[Original game](https://play.js13kgames.com/uniwax/). For local testing install Node and the Python requirements and run `python runtime_files.py "$UNIWAXGAME_PATH"` with UNIWAXGAME_PATH set to an empty directory. The image verifies the published page at build time.

The bridge runs the original island setup, item actions, opponent logic and win checks. Turns resolve without waiting for animation. It omits audio, menu navigation, purchases and undo, exposes full board state and starts each island with items 12 and 1 in place of progression rewards. Each transition replays the input prefix with native random state initialized to 42. Visual records use a schematic board. Reference solutions use beam search over the original transitions.

## Standard evaluation

Each of the [8 exams](../../tasks/uniwaxgame/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/8 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/uniwaxgame/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 8 wins, a losing control and recordings without a model call.
