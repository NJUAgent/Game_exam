# Mini Golf Mania

The nine exams cover every hole of the Carnival Park Showcase in [Mini Golf Mania by Luiz Vicente](https://github.com/LCmaster/minigolf). The [browser release](https://minigolfmania.vercel.app/) uses mouse or touch input. The adapter makes a drag on a virtual overhead viewport with the same slingshot controls.

## Native execution

Each run creates a fresh headless GameEngine and loads the original hole through CourseManager. AssetLoader reads the selected kit pieces from disk. It uses the original GLB data for sockets, colliders, ramps, hazards and the cup. WebGL, audio playback and external textures are unnecessary. The game retains its own welded surfaces, background terrain, kinematic blades, gravity, rolling friction, booster timing, hazard recovery and goal detection.

The adapter accepts `putt D P` and `wait`. D is a clockwise whole-degree bearing from north (negative z) in 0–359. P is an integer from 6 through 100 for the percentage of the full 2.4 m pullback. SlingshotInput receives pointer down, move and up events. Its native power curve and high-power jitter determine the launch. Attempting a putt while moving only advances time. A decision runs 15 frames at 60 Hz through `stepFrame` with two 120 Hz Rapier steps per frame. A cup event stops the action early. Waiting between requests freezes game time. The clock starts at zero, the session seeds the Three.js random stream with 42, and the park terrain keeps its native fixed seed.

The observation reports ball position and velocity, shot and hazard history, a short recent trace, windmill phase, the current high-power aim drift and a course diagram in metres. Each tile lists its type and the endpoints of the centre line. The replay shows an independent schematic of these public observations, with enlarged ball, flag and obstacle markers. The course rotates to fit the frame. The compass shows north, and the trees are decorative.

## Scoring

A birdie or better earns 1, par earns 0.8, and one, two or three strokes over par earn 0.6, 0.4 or 0.2 respectively. An unfinished hole earns zero. The reward arrives when the ball drops. Only full credit counts as success. Each hole allows three strokes beyond par. Only the native `cupSink` event awards points. The `score` metric is the fraction earned on that hole. A shot that skims over the rim does not count. Water or cliff recovery keeps the spent stroke. The attempt closes at a sink or when the final allowed stroke settles. The verifier checks the hole, par, shot chronology, hazard records, frame count, native cup event and resting ball position against the fixed objective. It does not require any particular route.

## Dependencies and host setup

The [pinned game revision](https://github.com/LCmaster/minigolf/tree/02221db622d6f42e701a6bb710fd28d76e5bef07) is [MIT licensed, copyright 2023 Luiz Vicente](https://github.com/LCmaster/minigolf/blob/02221db622d6f42e701a6bb710fd28d76e5bef07/LICENSE). The installer retains the license. The repository contains the adapter, scoring, tests and schematic renderer. Original game code, models, textures and sound are excluded from the repository.

At image build time, `runtime_files.py` downloads pinned modules and course dependencies from raw.githubusercontent.com. It verifies a SHA-256 digest over the ordered paths and file hashes before compilation. It also verifies each npm archive from registry.npmjs.org. TypeScript 5.9.3 transpiles the modules and the installer resolves relative ES module imports for Node. Three.js 0.155.0, Rapier 3D Compat 0.11.2 and simplex-noise 4.0.3 match the upstream lockfile. No package lifecycle scripts run. The adapter verifies the entire compiled tree before every session. A cold build requires network access. Missing or changed dependencies are setup errors.

Docker prepares the runtime automatically. For host tests, use Node.js 18 or later, install `requirements.txt`, then run the following from this directory with an empty cache destination.

```sh
export MINIGOLFMANIA_PATH="$HOME/.cache/minigolfmania-02221db"
python runtime_files.py "$MINIGOLFMANIA_PATH"
```

## Standard evaluation

Each of the [nine exams](../../tasks/minigolfmania/README.md) starts independently with seed 42. Each exam contributes one ninth of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/minigolfmania/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all nine wins, a losing control and recordings without a model call.
