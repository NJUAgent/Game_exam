# Get the Flock Outta Here

The build fetches the [js13kGames 2024 browser release](https://play.js13kgames.com/get-the-flock-outta-here/) and verifies its SHA-256. For local runs install Node and the Python requirements, set FLOCKHERD_PATH to an empty directory and run `python runtime_files.py "$FLOCKHERD_PATH"`.

The benchmark uses the original main herding map generator with a distinct fixed random stream per scenario. The Node bridge selects the default hopping character, skips the tutorial dialogue and plays the original updates at 60 ticks per simulated second. Audio and drawing are disabled. Leaving the main map for a side mission ends an attempt. The last three scenarios require actual pen entry, while the earlier scenarios score intermediate northbound checkpoints. Reference routes were found by searching the generated maps.

The agent sees a local terrain window, global positions and counters. The schematic video uses blue for the player, white for sheep, orange for side mission contacts, red for lethal terrain and yellow for the checkpoint or pen.

## Standard evaluation

Each of the [12 exams](../../tasks/flockherd/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/12 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/flockherd/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 12 wins, a losing control and recordings without a model call.
