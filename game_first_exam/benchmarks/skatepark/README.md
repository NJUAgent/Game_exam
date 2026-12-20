# Golden Hour Skatepark

These five exams add objectives to the free-skate mode of [Golden Hour Skatepark by StarKnightt](https://github.com/StarKnightt/skate-park). You can [play the browser release](https://starknightt.github.io/skate-park/) with the Pro controls. Each exam starts at the park's regular spawn, stationary, facing north. A bail ends the attempt. There is no autopilot, respawn, automatic grind or landing assistance.

## External game dependency

The [author's licence statement](https://github.com/StarKnightt/skate-park/blob/5215314c86de30a16f5a6d027f8f84c171852293/README.md#licence-and-credits) says the game code and artwork have no open-source licence. This repository contains the independent benchmark driver, observations, grading rules and recording diagram. The game remains an external dependency under its original terms.

At simulator build time, `runtime_files.py` fetches the [pinned revision](https://github.com/StarKnightt/skate-park/tree/5215314c86de30a16f5a6d027f8f84c171852293) and three npm archives matching its lockfile. It verifies SHA-256 before reading any member. TypeScript 5.9.3 compiles nine native modules to ES modules. The installer resolves relative imports for Node and installs the required parts of Three.js 0.186.1 and three-mesh-bvh 0.9.16. The adapter checks the resulting file tree before starting Node. No npm lifecycle scripts run. The simulator excludes models, textures, sound, browser rendering and the auto-ride module. A cold build needs GitHub codeload and the npm registry. Network failures or changed upstream archives are setup errors.

## Execution and observations

The driver uses the game's park builder, collision geometry, grind lines, input sampler, skateboard physics and trick tracker. Each decision holds a set of scripted keyboard keys for 18 steps at 120 Hz. Input is sampled and the native event queue and score are processed every tick. The first bail ends the current action early. The game-provided random generator is seeded with 42 for construction and seeded again for riding, so the balance perturbations are reproducible. Thinking time does not move the board.

The observation contains rider telemetry rounded to three decimals, the held input, recent event names, active and previous awards, native scores and the objective. Ground speed and finish speed use the reported velocity magnitude. The state fingerprint also covers the action history. The spectator frame shows a magnified board marker and a short trace over an isometric grid. The labelled course features are schematic, and the skyline is decorative. The diagram is recorded once per decision and at the initial position. The agent receives structured observations.

## Objectives and scoring

Each settled combo contributes its native value to total. The largest settled combo is best. Score = 0.65 × min(total / total target, 1) + 0.35 × min(best / best target, 1). Pending points do not count. A bail ends the run and preserves earlier settlements. Reaching a target does not stop play. Each step rewards the change in score. Full credit requires both targets. The isolated verifier checks each settlement and its multiplier against the elapsed ticks.

See the [five equally weighted sessions](../../tasks/skatepark/README.md) for all thresholds.

## Host setup

Docker prepares the dependency automatically. For standalone runs, install the Python packages in `requirements.txt` and use Node.js 18 or later. From this directory, install into a dedicated external cache and keep the environment variable set when running tests.

```sh
export SKATEPARK_PATH="$HOME/.cache/golden-hour-skatepark"
python runtime_files.py "$SKATEPARK_PATH"
```

## Standard evaluation

Suite 3.0.0 uses the continuous performance metric. Session 1 demonstrates a mixed line. Longer sessions demonstrate the native multiplier using repeated spinning Tre Flips. The game awards repeated tricks even when launched from rest.

Run `bash game_first_exam/tests/benchmarks/skatepark/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all five wins, a losing control and recordings without a model call.
