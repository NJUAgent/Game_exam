# Curling Simulator

Choose a broom line, turn and weight, hold the charge, release the stone and sweep while it travels. The game runs its live 120 Hz loop. Each frame lasts 1/120 second of simulated time. You can request one frame at a time or hold a control for several frames.

The adapter requires a separate authorized local installation of
[Curling Simulator at cc2567b](https://github.com/DaveHomeAssist/curling-simulator/tree/cc2567b4cfad713401a4a4bf68b2a71c3c827bd3).
The upstream author reserves all rights. The integration contains no upstream game
code, graphics or audio. No build or test fetches the game. Set `RCB_CURLING_SRC`
to a trusted installation root containing `package.json` and `src/`. The simulator
reads the local image at `/opt/game` and verifies the modules against
`upstream.json` before importing them. Never include a private game copy in the
repository or Docker build context.

For local checks with Node.js 18 or later, install the Python dependencies in
`requirements.txt` and run `bash game_first_exam/tests/run.sh curling`. For the
native test container, mount the same game root read-only at `/opt/game`.
Run `bash game_first_exam/tests/benchmarks/curling/verify_harbor.command` for
ten oracle sessions and a losing control. Public CI can check the suite inventory
without access to the external installation.

## Local preparation

After setting `RCB_CURLING_SRC`, run `python scripts/prepare_local_assets.py curling` from the repository root before starting Harbor. This verifies the exact files in `local-assets.json` and loads a digest-pinned image into the local Docker store. The simulator build reads that image without mounting a host directory at runtime. Neither the controller nor the verifier receives the assets. Do not push, export or share the local asset image, derived simulator images or their build cache. Re-run preparation after clearing Docker's image store.

## Delivery and grading

All 20 original challenges are included, two per exam. Each attempt uses the
game's own challenge setup, weight presets, charge meter, rotation, release,
sweeping, collisions, bounds, hog rule, ice wear and medal calculation.
The coding controller uses text commands to trigger the game's `bindInput`
keyboard and pointer listeners. The simulator advances `createLoop` at 120 Hz
while the controller holds a command. Timed commands can be as short as a
single frame. Input pauses between requests while the Harbor clock continues.

The numerical sheet replaces the browser display and exposes precise positions
and charge. The sampled preview comes from the game's guide line. It can differ
from the actual path. The recorded video diagrams decision boundaries.
The game retains ice wear across retries and drills in the same episode.
The exam limits retries and total decisions, and automatically loads the next
challenge on success or after the last allowed attempt. Each native drill is
a single stone. Scores only change at settlement.

The benchmark asks for gold in 18 drills. The reference reaches silver on
`peel-01` and bronze on `hit-roll-01`, so these are explicit lower targets.
Full credit requires meeting both stated targets. The best medal per drill counts,
with none, bronze, silver and gold worth 0, 1, 2 and 4 points. Divide by target
points and cap at one. The overall percentage is the mean of all 20 drill scores
times 100. See the [exam list](../../tasks/curling/README.md) for attempts and limits.

## Native comparison

With `RCB_CURLING_SRC` set, run
`python game_first_exam/tests/benchmarks/curling/compare_native.py`.
The comparison drives the installed game's state functions and live loop
directly beside the keyboard and pointer bridge. It checks the initial setup,
individual charge and travel frames, batched inputs, stone positions and
velocities, spin, contact, ice wear and final results. The 20 reference
deliveries matched across 51,017 charge and travel frames. Three include
sweeping. The final double takeout uses two sweep frames before coasting.

The independent verifier checks the metric against all three original,
inclusive medal limits for each drill. It also checks the order of settlements,
the attempt caps, the stopping condition and the normalized total.
