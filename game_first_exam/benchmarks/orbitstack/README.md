# Celestial Lighthouse

[Original game by Tom Hermans, js13kGames 2021](https://play.js13kgames.com/celestial-lighthouse/)

One independent exam per original level covers the full set of twelve. The bridge starts the selected level directly, seeds piece selection and advances the published game loop. Placement, rotating supports, gravity, contact with the core and the final stability test all come from the upstream script. The simulator ends on the first failure or win. Endless mode, retries, menus and record storage are disabled.

The simulator skips sound, decorative stars and canvas rendering. The observation and spectator use sampled native polygon outlines. A click gives 110 frames for the placement and next piece to appear. Wheel rotation takes five frames and waiting advances 30. A final click includes the remaining stability test. The play area uses a fixed 1000 by 1000 viewport.

The build fetches the published HTML and checks its SHA-256 digest. The game and assets remain external. Local tests require Node.js and the Python requirements. Set `ORBITSTACK_PATH` to an empty cache directory and run `python runtime_files.py "$ORBITSTACK_PATH"` from here.

## Standard evaluation

Version 2.0.0 sets the agent deadlines to 180 / 173 / 166 / 159 / 152 / 145 / 138 / 131 / 100 / 88 / 76 / 64 seconds in exam order. The simulator retains the same challenges, initial states, action caps and win conditions. Wall-clock deadlines include planning, model latency and tool calls. Allow for machine and network differences when comparing results.

Each of the [12 exams](../../tasks/orbitstack/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/12 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/orbitstack/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 12 wins, a losing control and recordings without a model call.
