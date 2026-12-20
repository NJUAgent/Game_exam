# Neverball

Ten official levels run on the [Neverball C server at 3d65ca448b721514dfaaf33f55e8d31231c6c862](https://github.com/Neverball/neverball/tree/3d65ca448b721514dfaaf33f55e8d31231c6c862). Each exam starts a fresh, uncompleted level with its usual locked goal. The [task index](../../tasks/neverball/README.md) links the live recordings and decision limits.

| Level | Original map | Gate | Bonus | Clock |
|---|---|---:|---:|---:|
| Goals | data/map-easy/goals.map | 10 | 20 | 45 s |
| Easy | data/map-easy/easy.map | 10 | 12 | 90 s |
| Peasy | data/map-easy/peasy.map | 10 | 12 | 120 s |
| Hole | data/map-easy/hole.map | 20 | 25 | 45 s |
| Corners | data/map-easy/corners.map | 50 | 55 | 60 s |
| Four | data/map-medium/four.map | 13 | 30 | 90 s |
| Greed | data/map-easy/greed.map | 24 | 45 | 90 s |
| Slalom | data/map-easy/slalom.map | 50 | 75 | 60 s |
| Zigzag | data/map-medium/zigzag.map | 50 | 55 | 60 s |
| Ring | data/map-hard/ring.map | 30 | 60 | 90 s |

## Engine and controls

The simulator builds the original `mapclib` and compiles each unedited map into SOL geometry. A separate native process runs `game_server_init` and `game_server_step(DT)`. Each command sets both joystick axes via `game_set_z` and `game_set_x` for up to 15 updates at 90 Hz. Manual camera 3 stays at the original orientation. The nine values per axis sample the native range from -1 to 1 in quarter steps. The server handles input smoothing, gravity, ball dynamics, collisions, pickups, goal detection, time-out and fall-out. The driver follows the single-level unlock rule in `ball/progress.c` after each update, calling `game_set_goal` once the quota is reached.

Entering an open gate earns 70%. Coin value earns up to 30%, proportional to the bonus target and capped there. A fall or an expired clock retains the coin component. All ten courses count equally. The binary win flag tracks the native goal, even when the bonus is incomplete. Native event order is preserved, including goal detection on a final clock tick. The single-precision clock reaches 45 seconds on tick 4050 and 90 seconds on tick 8101. Decision limits round those tick counts up to whole commands. Player thinking pauses the simulation. There is one attempt, without campaign progression, retries, camera rotation or prior save data. This fixed control sequence uses no random sampling.

The public structured observation supplies the static collision prisms and goals in `spec().course` plus dynamic ball telemetry and remaining coins on each response. The projection rounds horizontal prism coordinates to five decimals. All ten maps have stationary solids and fixed coins and goals. Task metadata declares static scenes because the server rotates the gravity vector under player control, with no independently moving obstacles. Momentum and rebounds persist between decisions. The audit video draws that geometry from above with a short motion trail at six frames per second, including the opening position. Neither the OpenGL client nor its audio runs in the simulator. The private fingerprint binds the source bundle and per-step server snapshot. The verifier checks the final measurements against the original clock, coin totals, fall plane, ring locations and terminal status. Floating-point trajectories can vary slightly across architectures.

## Source and licensing

`source.tar.gz` contains only unmodified upstream source files, material definitions, ten map files and the original LICENSE.md, under their original paths. Extract it with `tar -xzf source.tar.gz` in an empty directory to review the upstream files. `dimensions.json` records the original texture dimensions needed for UV generation. No bitmap data, compiled program or generated SOL file is stored in the bundle. The headless driver supplies plain file I/O and discards audiovisual notifications. `build.py` reads upstream camera and joystick defaults from config.c and isolates geometry constants from OpenGL declarations in a temporary build directory. Compile locally from this directory with Python 3.12 and a C compiler using `python build.py /tmp/neverball-build` and set `NEVERBALL_BIN=/tmp/neverball-build/neverball` for local tests. Docker builds use /opt/neverball.

The upstream code and levels retain their copyright notices and [Neverball licensing terms](https://github.com/Neverball/neverball/blob/3d65ca448b721514dfaaf33f55e8d31231c6c862/LICENSE.md). Neverball is GPL-2.0-or-later and share/ease.c is GPL-3.0. The headless C driver and combined native executable use GPL-3.0. The corresponding source and [GPL v2](GPL-2.0.txt) and [GPL v3](GPL-3.0.txt) texts are included here.

## Standard evaluation

Run `bash game_first_exam/tests/benchmarks/neverball/verify_harbor.command` to check all ten routes, the zero control and recordings.
