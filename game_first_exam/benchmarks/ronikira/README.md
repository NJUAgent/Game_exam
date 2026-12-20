# Roni and Kira

[Original js13kGames release](https://play.js13kgames.com/roni-and-kira/). The image fetches the published page at build time and verifies its SHA-256. No game files are included in this repository. For local tests install Node and the Python requirements, set RONIKIRA_PATH to an empty directory and run `python runtime_files.py "$RONIKIRA_PATH"`.

The bridge invokes the original board constructor, slide and completion functions in a fresh Node context. It replaces DOM animation and sound with synchronous collection counts. Each decision settles a whole slide. Observations expose visible board objects. Replays use schematic tiles. Progression across boards, no retries after death and shared action budgets are exam rules. Reference routes were found by breadth-first search over native moves.

## Standard evaluation

Version 3.0.0 sets the agent deadlines to 190 / 155 / 32 / 28 / 26 / 25 / 24 / 23 / 22 / 21 / 20 seconds in exam order. The simulator retains the same challenges, initial states, action caps and win conditions. Wall-clock deadlines include planning, model latency and tool calls. Allow for machine and network differences when comparing results.

Each of the [11 exams](../../tasks/ronikira/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/11 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/ronikira/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 11 wins, a losing control and recordings without a model call.
