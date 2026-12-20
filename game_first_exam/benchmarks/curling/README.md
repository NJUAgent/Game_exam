# Curling Simulator

The adapter requires a separate authorized local installation of
[Curling Simulator at cc2567b](https://github.com/DaveHomeAssist/curling-simulator/tree/cc2567b4cfad713401a4a4bf68b2a71c3c827bd3).
The upstream author reserves all rights. The integration contains no upstream game
code, graphics or audio. No build or test fetches the game. Set `RCB_CURLING_SRC`
to a trusted installation root containing `package.json` and `src/`. The simulator
mounts this location read-only as `/opt/game` and verifies the modules against
`upstream.json` before importing them. Never include a private game copy in the
repository or Docker build context.

For local checks with Node.js 18 or later, install the Python dependencies in
`requirements.txt` and run `bash game_first_exam/tests/run.sh curling`. For the
native test container, mount the same game root read-only at `/opt/game`.
Run `bash game_first_exam/tests/benchmarks/curling/verify_harbor.command` for
ten oracle sessions and a losing control. Public CI can check the suite inventory
without access to the external installation.

## Native challenge mode

All 20 upstream challenges are included, two per exam. Each attempt uses the game's
own challenge setup, aim, charge, spin, release, trajectory simulation, contact
resolution and final medal calculation. Fixed ice, the suggested weight preset
and no sweeping replace frame-by-frame controls. Broom position and charge are
quantized to millimetres and 0.01 percentage points respectively. Each retry
restores the same setup. The observation is a numerical sheet description with
the previous shot's sampled path. The replay is a schematic.

The benchmark asks for gold in 18 drills. The reference reaches silver on
`peel-01` and bronze on `hit-roll-01`, so these are explicit lower targets.
Full credit requires meeting both stated targets. The best medal per drill counts,
with none, bronze, silver and gold worth 0, 1, 2 and 4 points. Divide by target
points and cap at one. The overall percentage is the mean of all 20 drill scores
times 100. See the [exam list](../../tasks/curling/README.md) for attempts and limits.
