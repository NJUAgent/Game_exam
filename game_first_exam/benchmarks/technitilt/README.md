# Technicolor Tilt

[Game release](https://play.js13kgames.com/technicolor-tilt/). Docker verifies the published page at build time. For local tests install Node and the Python requirements and run `python runtime_files.py "$TECHNITILT_PATH"` with TECHNITILT_PATH set to an empty directory.

The [two exams](../../tasks/technitilt/README.md) start independently on different layouts with seed 42. The native engine switches to the other table after each boss. Upgrades and reserves carry over. The bridge invokes the original constructor and physics for 15 frames of held input per action. Audio, browser input handling and cosmetic effects are omitted. Schematic replays show moving objects and counters without static scenery.

## Standard evaluation

Defeat up to five consecutive bosses in one run. Each boss defeated earns 12 points. Native points earn another 40 × min(points / 50,000, 1). The normalized score is the sum divided by 100. Full credit requires all five bosses and at least 50,000 native points. A loss or budget stop retains credit based on the final state.

The suite averages the two values of `pinball_score`. During a battle, zero-based rank is the number of completed bosses. During the transition after a defeat and on the victory screen, the defeated boss is still displayed, so the count is rank plus one. Partial damage does not itself earn boss credit. Native points include drain penalties and the game's own final reserve bonus. Step reward is the change in normalized score and can be negative.

Each run allows 1250 decisions and 300 seconds. A native win or loss ends play. The agent timer starts at session launch and the simulator also checks time from the first request. The reference routes found by policy search beat all five bosses from both openings. Alternating launch and both flippers on the first table provides a zero-score loss control.

Run `bash game_first_exam/tests/benchmarks/technitilt/verify_harbor.command` in the project Harbor environment with Docker running to verify both wins, the loss control and recordings.
