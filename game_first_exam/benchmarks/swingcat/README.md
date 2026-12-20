# Swing A Cat

[Original game](https://play.js13kgames.com/swing-a-cat/). For local tests install Node and the Python requirements and run `python runtime_files.py "$SWINGCAT_PATH"` with SWINGCAT_PATH set to an empty directory.

Fourteen challenges start from selected positions on the single original map. The bridge invokes the pinned release's collision map, cat, grappling and pickup logic. It omits menus, audio and graphics. The interface samples eight frames per decision and discretizes aim into sixteen angles. Rope length adjustment is unavailable. A spike reset ends the trial. Landing tests are benchmark objectives; only the finish task requires the native four-leaf clover. The agent sees a local map and clover coordinates. A schematic display shows the same area. Reference inputs were found by seeded search and replayed from rest.

## Standard evaluation

Version 2.0.0 sets the agent deadlines to 180 / 174 / 104 / 82 / 75 / 70 / 66 / 62 / 59 / 56 / 53 / 50 / 47 / 44 seconds in exam order. The simulator retains the same challenges, initial states, action caps and win conditions. Wall-clock deadlines include planning, model latency and tool calls. Allow for machine and network differences when comparing results.

Each of the [14 exams](../../tasks/swingcat/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/14 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/swingcat/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 14 wins, a losing control and recordings without a model call.
